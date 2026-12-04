#!/usr/bin/env python3
"""One command: build corpus, build the resolved index for a checkout, run the router, score.

One scorer, two suites.

  public suite (always runs, mandatory; the only suite CI sees)
    authored long negatives (long_negatives.sample.json), no third-party skills, and the
    committed baseline.json + thresholds.json.
  private suite (additional gate; runs with --private, or when --private-dir is given)
    the same scorer on YOUR corpus in a private directory outside any git repo:
    --private-dir DIR or env RHIZE_ROUTING_PRIVATE_DIR, holding long_negatives.json (required),
    third_party_snapshot.json (optional), thresholds.json (optional; else the public one) and
    baseline.json. Its results go to DIR/results/ and --update-baseline writes DIR/baseline.json;
    nothing private is written inside the repo. A configured private dir without a corpus is an
    error, never a skip.

  python3 evals/skill-map-routing/run.py                      # public suite, results in ./out/
  python3 evals/skill-map-routing/run.py --check              # gate against the public baseline
  python3 evals/skill-map-routing/run.py --checkout ../wt-x --out /tmp/x --compare-to baseline.json
  python3 evals/skill-map-routing/run.py --private --check    # public gate, then the private gate
  python3 evals/skill-map-routing/run.py --private --update-baseline   # (re)write DIR/baseline.json

The corpus (eval rows, probes) is always built from the repo that holds this harness, so
different checkouts are measured on identical prompts. Only the router index, tag catalog,
inference code and route-core come from --checkout.
Outputs per suite: corpus.json, rows.json, resolved_index.json, inferred_signals.json,
routes.json, results.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import build_corpus  # noqa: E402
from make_resolved import (  # noqa: E402
    PRIVATE_BASELINE, PRIVATE_CORPUS, PRIVATE_ENV, PRIVATE_THRESHOLDS, resolve_private_dir, resolve_third_party,
)

PUBLIC_LONG_NEGATIVES = HERE / "long_negatives.sample.json"
PUBLIC_BASELINE = HERE / "baseline.json"
PUBLIC_THRESHOLDS = HERE / "thresholds.json"


def merged_rows(corpus: dict, long_path: Path, skill_ids: set[str]) -> list[dict]:
    rows = list(corpus["rows"])
    seen: set[str] = set()
    for r in json.loads(long_path.read_text(encoding="utf-8"))["rows"]:
        if r["id"] in seen:
            raise SystemExit(f"run.py: duplicate long-negative id {r['id']}")
        seen.add(r["id"])
        unknown = [a for a in r.get("acceptable", []) if a not in skill_ids]
        if unknown:
            raise SystemExit(f"run.py: {r['id']} lists unknown acceptable skill ids {unknown}")
        if r.get("expected") is not None and r["expected"] not in skill_ids:
            raise SystemExit(f"run.py: {r['id']} expects unknown skill id {r['expected']}")
        row = {
            "id": r["id"], "group": "long_negative", "source": long_path.name, "prompt": r["prompt"],
            "target": None, "should_trigger": False, "authored": "author-written",
            "kind": r.get("kind"), "acceptable": sorted(r.get("acceptable", [])),
        }
        if "expected" in r:
            row["expected"] = r["expected"]
        rows.append(row)
    return rows


def run_suite(label: str, co: Path, out: Path, long_path: Path, third_party: Path | None, node: str,
              thresholds: Path, baseline: Path | None, allow_row_drift: bool, update_baseline: Path | None,
              compare_to: str | None) -> int:
    print(f"== {label} suite ==")
    out.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    corpus = build_corpus.build(REPO)
    (out / "corpus.json").write_text(json.dumps(corpus, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    static = json.loads((REPO / "generated" / "skill-map.static.json").read_text(encoding="utf-8"))
    rows = merged_rows(corpus, long_path, {n["id"] for n in static["nodes"] if n.get("kind") == "skill"})
    (out / "rows.json").write_text(json.dumps(rows, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")

    def run(cmd):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.stderr.write(r.stdout + r.stderr)
            raise SystemExit(f"run.py: step failed: {' '.join(map(str, cmd[:3]))}")
        return r.stdout

    run([py, str(HERE / "make_resolved.py"), "--checkout", str(co),
         "--third-party", str(third_party) if third_party else "none",
         "--out", str(out / "resolved_index.json"), "--inferred-out", str(out / "inferred_signals.json")])
    run([node, str(HERE / "run_router.js"), str(co / "rhize-context-manager" / "hooks" / "lib" / "route-core.js"),
         str(out / "resolved_index.json"), str(out / "rows.json"), str(out / "routes.json")])

    cmd = [py, str(HERE / "score.py"), "--rows", str(out / "rows.json"), "--routes", str(out / "routes.json"),
           "--results", str(out / "results.json")]
    rc = subprocess.run(cmd).returncode
    if rc:
        return rc
    if update_baseline is not None:
        shutil.copyfile(out / "results.json", update_baseline)
        print(f"\nwrote {label} baseline {update_baseline}")
    if compare_to:
        print()
        subprocess.run([py, str(HERE / "score.py"), "--compare", compare_to, str(out / "results.json")])
    if baseline is not None:
        print()
        cmd = [py, str(HERE / "score.py"), "--check", str(baseline), "--thresholds", str(thresholds),
               "--results", str(out / "results.json")]
        if allow_row_drift:
            cmd.append("--allow-row-drift")
        return subprocess.run(cmd).returncode
    return 0


def private_inputs(private_dir: Path) -> dict:
    """Validate the configured private dir. A missing corpus is an error, never a skip."""
    if not private_dir.is_dir():
        raise SystemExit(f"run.py: private dir {private_dir} does not exist (create it with private_corpus.py init)")
    corpus = private_dir / PRIVATE_CORPUS
    if not corpus.is_file():
        raise SystemExit(f"run.py: private dir {private_dir} has no {PRIVATE_CORPUS}; the private suite cannot run")
    thresholds = private_dir / PRIVATE_THRESHOLDS
    return {
        "corpus": corpus,
        "third_party": resolve_third_party(None, private_dir),
        "thresholds": thresholds if thresholds.is_file() else PUBLIC_THRESHOLDS,
        "baseline": private_dir / PRIVATE_BASELINE,
        "out": private_dir / "results",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checkout", default=str(REPO), help="checkout under test (default: repo root of this harness)")
    ap.add_argument("--out", default=str(HERE / "out"), help="public-suite output directory (default: evals/skill-map-routing/out, git-ignored)")
    ap.add_argument("--long-negatives", default=str(PUBLIC_LONG_NEGATIVES), help="public-suite long-negative corpus (default: long_negatives.sample.json)")
    ap.add_argument("--third-party", default="none", help="public-suite third-party snapshot JSON, or 'none' (default)")
    ap.add_argument("--node", default=shutil.which("node") or "node")
    ap.add_argument("--compare-to", metavar="RESULTS", help="also print the public route-change list against this results.json")
    ap.add_argument("--check", metavar="BASELINE", nargs="?", const=str(PUBLIC_BASELINE),
                    help="gate the public suite against BASELINE (default: baseline.json); with --private also gate the private suite against DIR/baseline.json")
    ap.add_argument("--thresholds", default=str(PUBLIC_THRESHOLDS), help="public-suite thresholds")
    ap.add_argument("--strict-rows", action="store_true", help="(default; kept for compatibility)")
    ap.add_argument("--allow-row-drift", action="store_true", help="--check: warn instead of failing when the row set differs from the baseline")
    ap.add_argument("--private", action="store_true", help=f"also run the private suite (dir from --private-dir or env {PRIVATE_ENV})")
    ap.add_argument("--private-dir", help=f"private eval directory; implies --private (default: env {PRIVATE_ENV})")
    ap.add_argument("--update-baseline", action="store_true",
                    help="write this run's results as the baseline: DIR/baseline.json with --private, else the public baseline.json")
    args = ap.parse_args(argv)

    want_private = args.private or bool(args.private_dir)
    private_dir = resolve_private_dir(args.private_dir) if want_private else None
    if want_private and private_dir is None:
        ap.error(f"--private needs --private-dir or env {PRIVATE_ENV}")
    priv = private_inputs(private_dir) if private_dir is not None else None
    if priv and args.check and not args.update_baseline and not priv["baseline"].is_file():
        raise SystemExit(f"run.py: no private baseline at {priv['baseline']}; create it with --private --update-baseline")
    if not want_private and resolve_private_dir(None) is not None:
        print(f"note: {PRIVATE_ENV} is set; the private suite runs only with --private", file=sys.stderr)

    co = Path(args.checkout).resolve()
    rc_public = run_suite(
        "public", co, Path(args.out).resolve(), Path(args.long_negatives),
        None if args.third_party == "none" else Path(args.third_party), args.node, Path(args.thresholds),
        Path(args.check) if args.check else None, args.allow_row_drift,
        PUBLIC_BASELINE if args.update_baseline and not want_private else None, args.compare_to,
    )
    if priv is None:
        return rc_public
    print()
    rc_private = run_suite(
        "private", co, priv["out"], priv["corpus"], priv["third_party"], args.node, priv["thresholds"],
        priv["baseline"] if args.check else None, args.allow_row_drift,
        priv["baseline"] if args.update_baseline else None, None,
    )
    print(f"\npublic suite: {'pass' if rc_public == 0 else 'FAIL'}; private suite: {'pass' if rc_private == 0 else 'FAIL'}")
    return 1 if (rc_public or rc_private) else 0


if __name__ == "__main__":
    raise SystemExit(main())
