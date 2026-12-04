"""Prepare shared-agenda updates from verified provider reads. JSON stdin/stdout, no network.

canvas-lock is the only operation that touches the local filesystem: it creates or removes
one lock file per canvas under RHIZE_AGENDA_LOCK_DIR (default ~/.claude/rhize-ops/locks).
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import uuid

from delegation_lint import lint


def instant(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("An explicit timezone is required")
    return stamp.astimezone(timezone.utc)


def meeting_window(data):
    now = instant(data["now"])
    people = {email.casefold() for email in data["editors"]}
    if len(people) != 2:
        raise ValueError("Expected two distinct editors")
    meetings = {}
    for event in data["events"]:
        series = event.get("recurringEventId")
        if series not in data["seriesIds"] or event.get("status") != "confirmed":
            continue
        if event.get("attendeesOmitted") or not event.get("start", {}).get("dateTime"):
            continue
        attendees = event.get("attendees", [])
        organizer = event.get("organizer", {}).get("email", "").casefold()
        audience = {p.get("email", "").casefold() for p in attendees} | {organizer}
        if audience != people or any(p.get("responseStatus") == "declined" for p in attendees):
            continue
        original = instant(event["originalStartTime"]["dateTime"]).isoformat()
        meetings[(series, original)] = event
    previous, following = [], []
    for event in meetings.values():
        start = instant(event["start"]["dateTime"])
        if start > now:
            following.append((start, event))
        elif instant(event["end"]["dateTime"]) <= now:
            previous.append((start, event))
    last = max((t for t, _ in previous), default=None)
    first = min((t for t, _ in following), default=None)
    return {"previous": [e for t, e in previous if t == last],
            "next": [e for t, e in following if t == first]}


JIRA_EMOJI = {"Created": "\U0001F195", "Completed": "\u2705"}


def jira_rows(data):
    start, cutoff = instant(data["since"]), instant(data["asOf"])
    if cutoff <= start:
        raise ValueError("Invalid meeting window")
    visible = set(data["sharedIssueIds"])
    categories = data["statusCategories"]
    rows = {}
    for issue in data["issues"]:
        issue_id = issue["id"]
        if issue_id not in visible:
            continue
        key = issue["key"]
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", key) or not issue_id.isdecimal():
            raise ValueError("Invalid Jira issue identity")
        fields = issue["fields"]
        kinds = []
        if start <= instant(fields["created"]) < cutoff:
            kinds.append("Created")
        for history in issue["history"]:
            if not start <= instant(history["created"]) < cutoff:
                continue
            for item in history["items"]:
                if item.get("fieldId", item.get("field")) != "status":
                    continue
                if categories[item["to"]] == "done" and (not item.get("from") or categories[item["from"]] != "done"):
                    kinds.append("Completed")
        kind_name = ((fields.get("issuetype") or {}).get("name") or "").casefold()
        bug = " \U0001F41B" if kind_name == "bug" else ""
        for kind in set(kinds):
            rows[(kind, key)] = {"id": f"{issue_id}-{kind}",
                                 "text": f"{JIRA_EMOJI[kind]}{bug} {key} · {' '.join(fields['summary'].split())}",
                                 "url": f"{data['baseUrl']}/browse/{key}"}
    return [rows[k] for k in sorted(rows)]


def anchor(*parts):
    return "agenda_" + hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def line(value):
    if (not value.strip() or not value.isprintable()
            or any(f["severity"] == "FAIL" for f in lint(value, "attachment-body", 1500, 3000))):
        raise ValueError("Unsafe agenda text")
    return value


def units(text):
    return len(text.encode("utf-16-le")) // 2


def docs_update(data):
    doc = data["document"]
    if doc["documentId"] != data["documentId"] or not doc["revisionId"]:
        raise ValueError("Agenda identity or revision missing")
    group = data["group"]
    if group not in ("discussion", "jira"):
        raise ValueError("Unknown agenda section")
    meeting = anchor(data["seriesId"], instant(data["originalStart"]).isoformat())
    section = anchor(meeting, group)
    content = doc
    if doc.get("tabs") is not None:
        tabs = doc["tabs"]
        if len(tabs) != 1 or tabs[0].get("childTabs") or tabs[0].get("parentTabId"):
            raise ValueError("Select a single-tab agenda")
        content = tabs[0].get("documentTab", tabs[0])
    ranges = content.get("namedRanges") or {}
    paragraphs = content["body"]["content"]

    def after_heading(name):
        names = ranges[name]["namedRanges"]
        if len(names) != 1 or len(names[0]["ranges"]) != 1:
            raise ValueError("Ambiguous agenda heading")
        index = names[0]["ranges"][0]["startIndex"]
        for p in paragraphs:
            if p.get("startIndex", 0) <= index < p["endIndex"] and "paragraph" in p:
                return p["endIndex"]
        raise ValueError("Agenda heading unavailable")

    pending = {}
    for row in data["rows"]:
        if not row["id"]:
            raise ValueError("Missing row ID")
        name = anchor(section, row["id"])
        if name not in ranges:
            pending[name] = row
    if not pending and (group != "jira" or section in ranges):
        return {"requests": [], "status": "already present"}
    lines = []
    if section in ranges:
        index = after_heading(section)
    else:
        index = after_heading(meeting) if meeting in ranges else 1
        if meeting not in ranges:
            lines.append((meeting, line(data["meetingLabel"]), "HEADING_1", None))
        lines.append((section, line(data["sectionLabel"]), "HEADING_2", None))
    for name, row in pending.items():
        url = row.get("url")
        if url and not re.fullmatch(r"https://[^\s<>]+", url):
            raise ValueError("Invalid task URL")
        lines.append((name, "• " + line(row["text"]), "NORMAL_TEXT", url))
    # Google reserves the final newline. A human may have deleted our trailing blank.
    prefix = ""
    if index >= paragraphs[-1]["endIndex"]:
        index = paragraphs[-1]["endIndex"] - 1
        prefix = "\n"
    text = prefix + "".join(value + "\n" for _, value, _, _ in lines)
    requests = [{"insertText": {"location": {"index": index}, "text": text}}]
    pos = index + len(prefix)
    for name, value, style, url in lines:
        end = pos + units(value)
        span = {"startIndex": pos, "endIndex": end}
        requests.append({"updateParagraphStyle": {"range": span,
                         "paragraphStyle": {"namedStyleType": style}, "fields": "namedStyleType"}})
        requests.append({"createNamedRange": {"name": name, "range": span}})
        if url:
            requests.append({"updateTextStyle": {"range": span, "textStyle": {"link": {"url": url}},
                                                 "fields": "link"}})
        pos = end + 1
    return {"writeControl": {"requiredRevisionId": doc["revisionId"]}, "requests": requests}


TAG_TOKEN = re.compile(r"\[agenda:([^\]\n]*?)\\?\]")
STALE_SECONDS = 900


class Held(Exception):
    """A lock is held; main prints the payload and exits 3."""

    def __init__(self, payload):
        super().__init__("held")
        self.payload = payload


def tag_key(*parts):
    return anchor(*parts)[len("agenda_"):][:32]


def tag_pattern(key):
    # New writes carry the key as the whole fragment of a link target, so no code is visible.
    # A legacy visible tag still counts, as written or backslash-escaped by a markdown export.
    return re.compile(r"\]\(https://[^\s<>()\[\]#]+#agenda-" + re.escape(key) + r"\)"
                      r"|\\?\[agenda:" + re.escape(key) + r"\\?\]")


def marker(url, key):
    return f"[\u00b7]({url}#agenda-{key})"


def canvas_read(data):
    canvas = data["canvas"]
    if not isinstance(canvas, dict) or canvas["canvas_id"] != data["canvasId"]:
        raise ValueError("Agenda identity missing")
    text = canvas["markdown_content"]
    mapping = canvas["section_id_mapping"]
    if not isinstance(text, str) or not isinstance(mapping, dict):
        raise TypeError("Canvas read malformed")
    return text, mapping


def tag_count(text, key):
    return len(tag_pattern(key).findall(text))


def canvas_text(value):
    value = line(value)
    if "[agenda:" in value or "#agenda-" in value:
        raise ValueError("Unsafe agenda text")
    return value


def canvas_update(data):
    text, mapping = canvas_read(data)
    group = data["group"]
    if group not in ("discussion", "jira"):
        raise ValueError("Unknown agenda section")
    # Same derivation as docs_update, so both providers agree on every key.
    meeting_anchor = anchor(data["seriesId"], instant(data["originalStart"]).isoformat())
    section_anchor = anchor(meeting_anchor, group)
    meeting = meeting_anchor[len("agenda_"):][:32]
    section = section_anchor[len("agenda_"):][:32]
    home = data["canvasUrl"]
    if not isinstance(home, str) or not re.fullmatch(r"https://[^\s<>()\[\]#]+", home):
        raise ValueError("Invalid canvas URL")
    warnings = sorted({t for t in TAG_TOKEN.findall(text) if not re.fullmatch(r"[0-9a-f]{32}", t)})
    conflicts = {}

    def present(key):
        count = tag_count(text, key)
        if count > 1:
            conflicts[key] = count
        return count > 0

    def locate(key):
        found = [sid for sid, value in mapping.items() if tag_pattern(key).search(value or "")]
        if len(found) != 1:
            raise ValueError("Ambiguous agenda anchor")
        return found[0]

    pending, seen = [], set()
    for row in data["rows"]:
        if not row["id"]:
            raise ValueError("Missing row ID")
        if row["id"] in seen:
            raise ValueError("Duplicate row ID")
        seen.add(row["id"])
        key = tag_key(section_anchor, row["id"])
        if not present(key):
            pending.append((key, row))
    has_meeting, has_section = present(meeting), present(section)
    result = {"conflicts": [{"key": k, "count": n} for k, n in conflicts.items()],
              "warnings": warnings}
    if not pending and (group != "jira" or has_section):
        return {"operations": [], "keys": [], **result, "status": "already present"}
    rows = []
    for key, row in pending:
        value = canvas_text(row["text"])
        url = row.get("url")
        if url:
            if not re.fullmatch(r"https://[^\s<>()\[\]]+", url) or "#agenda-" in url:
                raise ValueError("Invalid task URL")
            label = value.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
            rows.append(f"- [{label}]({url}) {marker(home, key)}")
        else:
            rows.append(f"- {value} {marker(home, key)}")
    body = "\n".join(rows)
    heading = f"### {canvas_text(data['sectionLabel'])} {marker(home, section)}"
    if has_section:
        operation = {"edit_type": "append", "section_id": locate(section), "content": body}
    elif has_meeting:
        content = heading + ("\n\n" + body if body else "")
        operation = {"edit_type": "append", "section_id": locate(meeting), "content": content}
    else:
        content = (f"## {canvas_text(data['meetingLabel'])} {marker(home, meeting)}\n\n" + heading
                   + ("\n\n" + body if body else ""))
        newest = next((sid for sid, value in mapping.items()
                       if re.match(r"## [^\n]*(\[agenda:|#agenda-[0-9a-f]{32}\))", (value or "").lstrip())),
                      None)
        if newest:
            operation = {"edit_type": "prepend", "section_id": newest, "content": content}
        elif mapping:
            # Slack rejects an append without a section, so anchor a first meeting to the last one.
            last = max(mapping, key=lambda sid: text.rfind(mapping[sid]) if mapping[sid] else -1)
            operation = {"edit_type": "append", "section_id": last, "content": content}
        else:
            operation = {"edit_type": "append", "content": content}
    return {"operations": [operation], "keys": [k for k, _ in pending], **result}


def canvas_verify(data):
    text, _ = canvas_read(data)
    out = {"verified": [], "duplicated": [], "missing": []}
    for key in data["keys"]:
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            raise ValueError("Invalid agenda key")
        count = tag_count(text, key)
        out["verified" if count == 1 else "duplicated" if count else "missing"].append(key)
    return out


def lock_path(canvas_id):
    if not isinstance(canvas_id, str) or not canvas_id:
        raise ValueError("Agenda identity missing")
    root = os.environ.get("RHIZE_AGENDA_LOCK_DIR") or str(Path.home() / ".claude/rhize-ops/locks")
    os.makedirs(root, mode=0o700, exist_ok=True)
    digest = hashlib.sha256(canvas_id.encode()).hexdigest()[:16]
    return Path(root) / f"agenda-{digest}.lock"


def lock_state(path):
    try:
        held = json.loads(path.read_text())
        age = (datetime.now(timezone.utc) - instant(held["acquiredAt"])).total_seconds()
        return held, age
    except FileNotFoundError:
        raise ValueError("No agenda lock") from None
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return {}, datetime.now(timezone.utc).timestamp() - path.stat().st_mtime


def canvas_lock(data):
    action = data["action"]
    path = lock_path(data["canvasId"])
    if action == "acquire":
        token = uuid.uuid4().hex
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            _, age = lock_state(path)
            raise Held({"status": "held", "ageSeconds": max(0, int(age))}) from None
        with os.fdopen(fd, "w") as handle:
            json.dump({"token": token,
                       "acquiredAt": datetime.now(timezone.utc).isoformat(timespec="seconds")}, handle)
        return {"status": "acquired", "token": token}
    held, age = lock_state(path)
    if action == "release":
        if not data.get("token") or held.get("token") != data["token"]:
            raise ValueError("Agenda lock token mismatch")
    elif action == "break":
        if data.get("confirmStale") is not True or age <= STALE_SECONDS:
            raise ValueError("Agenda lock is not confirmed stale")
        # Another session may have released and re-acquired since the age check.
        if lock_state(path)[0] != held:
            raise ValueError("Agenda lock changed")
    else:
        raise ValueError("Unknown lock action")
    try:
        path.unlink()
    except FileNotFoundError:
        raise ValueError("No agenda lock") from None
    return {"status": "released" if action == "release" else "broken"}


def main():
    modes = {"window": meeting_window, "jira": jira_rows, "docs": docs_update,
             "canvas": canvas_update, "canvas-verify": canvas_verify, "canvas-lock": canvas_lock}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=modes)
    operation = parser.parse_args().operation
    # The canvas operations also reject malformed shapes and lock-file errors with exit 2.
    extra = (AttributeError, OSError) if operation.startswith("canvas") else ()
    try:
        print(json.dumps(modes[operation](json.load(sys.stdin))))
    except Held as held:
        print(json.dumps(held.payload))
        return 3
    except (KeyError, TypeError, ValueError, IndexError) + extra as exc:
        print(f"Agenda input could not be verified ({type(exc).__name__})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
