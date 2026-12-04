#!/usr/bin/env python3
"""Build YOUR private long-negative corpus for the routing harness's private suite.

The private corpus is your own data, built from prompts in your own sessions. It lives in an
untracked directory outside any git repo; only its path is configured (env
RHIZE_ROUTING_PRIVATE_DIR). Every prompt is redacted (rhize-context-manager/scripts/
pilot_redaction.py: credentials, emails, phone numbers and similar identifiers) before it is stored.

  private_corpus.py init [--dir DIR]
        Create DIR (default: $RHIZE_ROUTING_PRIVATE_DIR, else
        ~/.local/share/rhize/evals/skill-map-routing) with mode 0700, an empty long_negatives.json
        and a thresholds.json that adds a baseline-relative long-negative fire-rate gate.
  private_corpus.py add --id ID [--kind KIND] [--expected SKILL_ID|none] [--acceptable SKILL_ID ...]
                        [--prompt TEXT | --prompt-file FILE]   (otherwise the prompt is read from stdin)
        Redact the prompt and append one row. `--expected none` asserts that nothing fires.

Then run the gate: python3 evals/skill-map-routing/run.py --private --update-baseline (once), and
python3 evals/skill-map-routing/run.py --private --check on each candidate commit.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "rhize-context-manager" / "scripts"))
from make_resolved import PRIVATE_CORPUS, PRIVATE_ENV, PRIVATE_THRESHOLDS  # noqa: E402

DEFAULT_DIR = Path("~/.local/share/rhize/evals/skill-map-routing")


def target_dir(arg: str | None) -> Path:
    value = arg or os.environ.get(PRIVATE_ENV) or str(DEFAULT_DIR)
    return Path(value).expanduser().resolve()


def inside_git_repo(path: Path) -> Path | None:
    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            return parent
    return None


def write_private(path: Path, doc: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def cmd_init(args) -> int:
    d = target_dir(args.dir)
    repo = inside_git_repo(d)
    if repo is not None:
        raise SystemExit(f"private_corpus: {d} is inside the git repo {repo}; choose a directory outside any repo")
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    corpus = d / PRIVATE_CORPUS
    if not corpus.exists():
        write_private(corpus, {"note": "Private long negatives: redacted prompts from your own sessions. Never commit.", "rows": []})
    thresholds = d / PRIVATE_THRESHOLDS
    if not thresholds.exists():
        public = json.loads((HERE / "thresholds.json").read_text(encoding="utf-8"))
        gates = public["gates"] + [{"id": "long_negative_fire_rate", "metric": "summary.long_negatives.fire_rate",
                                    "op": "<=", "value": "baseline"}]
        write_private(thresholds, {"note": "Private-suite gates. Tune cutoffs on your own corpus here, never in the repo.",
                                   "gates": gates})
    print(f"private dir ready: {d}")
    print(f"configure it with: export {PRIVATE_ENV}={d}")
    return 0


def read_prompt(args) -> str:
    if args.prompt is not None:
        return args.prompt
    if args.prompt_file:
        return Path(args.prompt_file).read_text(encoding="utf-8")
    return sys.stdin.read()


def cmd_add(args) -> int:
    import pilot_redaction  # stdlib-only redactor shared with the context-doctor pilot

    d = target_dir(args.dir)
    corpus = d / PRIVATE_CORPUS
    if not corpus.is_file():
        raise SystemExit(f"private_corpus: {corpus} does not exist; run `private_corpus.py init` first")
    doc = json.loads(corpus.read_text(encoding="utf-8"))
    if any(r["id"] == args.id for r in doc["rows"]):
        raise SystemExit(f"private_corpus: id {args.id} already exists")
    text, _truncated = pilot_redaction.sanitize(read_prompt(args).strip(), pilot_redaction.PROMPT_LIMIT)
    if not text:
        raise SystemExit("private_corpus: empty prompt")
    row = {"id": args.id, "kind": args.kind, "prompt": text}
    if args.expected is not None:
        row["expected"] = None if args.expected == "none" else args.expected
    if args.acceptable:
        row["acceptable"] = sorted(set(args.acceptable))
    doc["rows"].append(row)
    write_private(corpus, doc)
    print(f"added {args.id} ({len(doc['rows'])} rows)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--dir")
    p_add = sub.add_parser("add")
    p_add.add_argument("--dir")
    p_add.add_argument("--id", required=True)
    p_add.add_argument("--kind", default="own-session")
    p_add.add_argument("--expected", help="skill id that must be the top route, or 'none' (nothing may fire)")
    p_add.add_argument("--acceptable", nargs="*", default=[])
    src = p_add.add_mutually_exclusive_group()
    src.add_argument("--prompt")
    src.add_argument("--prompt-file")
    args = ap.parse_args(argv)
    return cmd_init(args) if args.cmd == "init" else cmd_add(args)


if __name__ == "__main__":
    raise SystemExit(main())
