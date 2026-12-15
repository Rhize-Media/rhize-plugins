"""Join Codex native completed turns to private trial receipts. Never infer task quality."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import tempfile

from skill_study_report import digest, first_eligible, load, report, reviewed_outcome
from typed_decisions.transcripts import codex_executed_skill_reads

STUDY = "codex-skill-advice-v1"
ROOT = Path.home() / ".local/share/rhize/codex-skill-advice-study-v1"
REPLY = re.compile(r"Laya ([a-f0-9]{32}) (follow|challenge|neither|abstain) "
                   r"(fit|wrong_choice|missing_candidate|wrong_question|uncertain)(?: (incumbent|unlisted))?")


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("missing timezone")
    return dt.timestamp()


def publish(path, value):
    raw = json.dumps(value, sort_keys=True).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(raw)
        tmp.flush()
        os.fsync(tmp.fileno())
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != raw:
                raise ValueError("conflicting study evidence")


def completed(path, assignment):
    """Only retain hashes and final feedback. Never use a nearby or interrupted task."""
    if path.resolve() != path.absolute() or not path.is_file() or path.stat().st_size > 512 << 20:
        raise ValueError("unsafe rollout")
    current = None
    with path.open("rb") as stream:
        for number, raw in enumerate(iter(lambda: stream.readline(8 << 20), b""), 1):
            if not raw.endswith(b"\n"):
                if len(raw) == 8 << 20:
                    raise ValueError("oversize rollout line")
                break
            row = json.loads(raw)
            p = row["payload"]
            if number == 1:
                sid = p["id"]
                surface = {("vscode", "Codex Desktop"): "desktop", ("cli", "codex_cli_rs"): "cli"}.get(
                    (p.get("source"), p.get("originator")))
                if (row["type"] != "session_meta" or p.get("thread_source") != "user" or not surface
                        or p.get("forked_from_id") or p.get("session_id", sid) != sid
                        or digest(sid.encode()) != assignment["session"] or not path.name.endswith("-"+sid+".jsonl")
                        or assignment["created"] != p["timestamp"] or assignment["surface"] not in (surface, "validation")
                        or assignment["arm"] != ("control" if int(digest((STUDY+":"+sid).encode())[:2], 16) < 128 else "live")):
                    raise ValueError("wrong rollout")
            if row["type"] != "event_msg":
                continue
            kind, turn = p.get("type"), p.get("turn_id")
            if kind == "task_started" and turn:
                current = dict(start=stamp(row["timestamp"]), turn=turn, reads=set(), lines={})
            elif not current or turn != current["turn"]:
                continue
            elif kind == "item_completed":
                item = p["item"]
                if item["type"] == "UserMessage":
                    if "prompt" in current or p.get("thread_id", sid) != sid:
                        current = None
                        continue
                    text = "".join(b["text"] for b in item["content"] if b["type"] == "text")
                    current.update(prompt=digest(text.encode()), submitted=stamp(row["timestamp"]))
                    current["lines"][str(number)] = digest(raw)
                for ref in codex_executed_skill_reads(row):
                    current["reads"].add(digest((item["id"] + ref).encode()))
            elif kind == "task_complete":
                last = p.get("last_agent_message")
                if "prompt" in current and isinstance(last, str) and last.strip():
                    current["lines"][str(number)] = digest(raw)
                    yield dict(current, at=row["timestamp"], reply=last.strip().splitlines()[-1].strip())
                current = None
            elif kind == "turn_aborted":
                current = None


def reconcile(folder, t, task):
    token = t["token"]
    delivery = load(folder / (token + ".delivered.json"))
    # The shared router stores the payload hash in the turn only for an offer.
    if delivery["token"] != token or (t["offered"] and delivery["payloadHash"] != t["payloadHash"]):
        raise ValueError("delivery mismatch")
    identity = {k: t[k] for k in ("session", "token", "promptHash")}
    publish(folder / (token + ".stop.json"), dict(identity, at=task["at"], lineHashes=task["lines"]))
    for invocation in task["reads"]:
        publish(folder / (token + "." + invocation + ".skill.json"), dict(identity, via="skill_file_read"))
    if not t["offered"]:
        return
    match = REPLY.fullmatch(task["reply"])
    if not match or match[1] != token or (match[4] and match[2] != "challenge"):
        if "Laya " + token in task["reply"]:
            publish(folder / (token + ".malformed.json"), {"token": token})
        return
    feedback = dict(identity, messageHash=t["messageHash"], payloadHash=t["payloadHash"],
                    response=match[2], reason=match[3], alternative=match[4], at=task["at"],
                    basis="native_codex_completed_turn")
    file = folder / (token + ".feedback.json")
    if file.exists() and load(file) != feedback:
        file = folder / (token + ".conflict.json")
    publish(file, feedback)


def collect(root, sessions, assessment=None):
    cfg = load(root / "config.json")
    if (cfg["study"] != STUDY or root.resolve() != root.absolute()
            or (root == ROOT) != (cfg["population"] == "live")):
        raise ValueError("wrong study root")
    # The admin writes compact JSON. A stop appends its timestamp and flips
    # enabled, but already completed tasks still belong to the original hash.
    original = dict(cfg, enabled=True)
    original.pop("stopped", None)
    config_hash = digest(json.dumps(original, separators=(",", ":")).encode())
    report(root)  # validate the complete assigned population before writing
    folders = {f.parent.name: f.parent for f in (root / "sessions").glob("*/assignment.json")}
    paths = {key: [] for key in folders}
    if paths:
        for path in sessions.glob("*/*/*/rollout-*.jsonl"):
            key = digest(path.stem[-36:].encode())
            if key in paths:
                paths[key].append(path)
    pending, held, submitted = [], 0, False
    for key, folder in sorted(folders.items()):
        if folder.resolve() != folder.absolute():
            raise ValueError("unsafe session")
        assignment = load(folder / "assignment.json")
        if assignment["config"] != config_hash:
            raise ValueError("assignment config mismatch")
        if not cfg["start"] <= assignment["created"] < cfg["end"] or len(paths[key]) != 1:
            held += 1
            continue
        turns = sorted((load(f) for f in folder.glob("*.turn.json")), key=lambda t: (t["at"], t["token"]))
        first = first_eligible(turns)
        try:
            tasks = list(completed(paths[key][0], assignment))
        except (ValueError, OSError, KeyError, TypeError):
            held += 1
            continue
        for t in turns:
            if not cfg["start"] <= t["at"] < cfg["end"] or not (folder / (t["token"]+".delivered.json")).exists():
                continue
            def matches(task, receipt):
                return (receipt["promptHash"] == task["prompt"]
                        and task["start"]-5 <= stamp(receipt["at"]) <= task["submitted"]+10)
            found = [task for task in tasks if matches(task, t)]
            if len(found) != 1 or sum(matches(found[0], other) for other in turns) != 1:
                continue
            task = found[0]
            reconcile(folder, t, task)
            if t != first:
                continue
            identity = {k: t[k] for k in ("session", "token", "promptHash")}
            evidence = dict(identity, lineHashes=task["lines"])
            if assessment and assessment.get("session") == key:
                submit(folder, t, evidence, assessment)
                submitted = True
            if not (folder / "task-review.json").exists():
                pending.append(evidence)
    if assessment and not submitted:
        raise ValueError("no verified index task")
    return dict(study=report(root), pending=pending, heldSessions=held)


def submit(folder, turn, expected, assessment):
    if (set(assessment) != set(expected) | {"reviewer", "result", "rationale", "irrelevantInterruptions"}
            or any(assessment[k] != v for k, v in expected.items())
            or assessment["reviewer"] not in ("independent_verifier", "explicit_user_review")
            or assessment["result"] not in ("accepted_without_rework", "material_rework", "unsuccessful")
            or not isinstance(assessment["rationale"], str) or not 20 <= len(assessment["rationale"]) <= 2000
            or type(assessment["irrelevantInterruptions"]) is not int or assessment["irrelevantInterruptions"] < 0):
        raise ValueError("invalid assessment")
    evidence = folder / "task-review.evidence"
    file = folder / "task-review.json"
    if file.exists() and not evidence.exists():
        raise ValueError("incomplete previous review")
    publish(evidence, assessment)
    publish(file, dict(schema="codex-skill-task-review-v1", basis=assessment["reviewer"],
                       session=turn["session"], token=turn["token"], promptHash=turn["promptHash"],
                       evidenceSha256=digest(evidence.read_bytes()), result=assessment["result"],
                       irrelevantInterruptions=assessment["irrelevantInterruptions"]))
    reviewed_outcome(file, turn["session"], turn, "codex")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assessment", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(json.dumps(collect(ROOT, Path.home()/".codex/sessions", load(args.assessment) if args.assessment else None)))
