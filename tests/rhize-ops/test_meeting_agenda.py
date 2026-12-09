import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "rhize-ops/scripts/meeting_agenda.py"
PAIR = ["alex@example.org", "jo@example.org"]
START = "2026-03-09T13:00:00Z"


def run(operation, **data):
    result = subprocess.run([sys.executable, str(SCRIPT), operation], input=json.dumps(data),
                            text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def event(key, start, end, **changes):
    return {"id": key, "recurringEventId": key, "originalStartTime": {"dateTime": start},
            "start": {"dateTime": start}, "end": {"dateTime": end}, "status": "confirmed",
            "organizer": {"email": PAIR[0]}, "attendees": [{"email": PAIR[1]}], **changes}


def test_real_occurrences_across_series_weekend_and_dst():
    previous = event("midweek", "2026-03-05T12:00:00-05:00", "2026-03-05T13:00:00-05:00")
    following = event("weekly", START, "2026-03-09T14:00:00Z")
    friday = event("midweek", "2026-03-06T12:00:00-05:00", "2026-03-06T13:00:00-05:00")
    result = run("window", now="2026-03-06T10:00:00-05:00", editors=PAIR, seriesIds=["weekly", "midweek"],
                 events=[dict(friday, status="cancelled"), previous, following,
                         dict(friday, attendees=[{"email": PAIR[1], "responseStatus": "declined"}]),
                         dict(friday, attendeesOmitted=True),
                         dict(friday, attendees=[{"email": PAIR[1]}, {"email": "other@example.org"}])])
    assert result == {"previous": [previous], "next": [following]}


def test_move_and_tie_are_visible_and_no_match_is_empty():
    moved = event("a", START, "2026-03-09T14:00:00Z", originalStartTime={"dateTime": "2026-03-07T13:00:00Z"})
    other = dict(moved, id="b", recurringEventId="b")
    args = dict(now="2026-03-08T00:00:00Z", editors=PAIR, seriesIds=["a", "b"])
    assert run("window", **args, events=[moved, other]) == {"previous": [], "next": [moved, other]}
    assert run("window", **args, events=[]) == {"previous": [], "next": []}


def test_created_completed_reopened_and_issue_visibility():
    cutoff = "2026-03-10T13:00:00Z"
    def change(at, before, after):
        return {"created": at, "items": [{"fieldId": "status", "from": before, "to": after}]}
    issue = {"id": "55", "key": "APP-1", "fields": {"summary": "Demo", "created": START},
             "history": [change(START, "1", "2"), change(START, "2", "3"), change(START, "3", "1")]}
    others = [dict(issue, id="56", key="APP-2"), dict(issue, id="57", key="APP-3",
              fields={"created": cutoff, "summary": "Outside"}, history=[change(cutoff, "1", "2")]),
              dict(issue, id="58", key="APP-4", fields={"created": "2025-01-01T00:00:00Z", "summary": "Old"},
                   history=[change(START, "2", "3")])]
    rows = run("jira", since=START, asOf=cutoff, baseUrl="https://example.atlassian.net",
               sharedIssueIds=["55", "57", "58"], statusCategories={"1": "new", "2": "done", "3": "done"},
               issues=[issue, *others])
    assert {r["id"] for r in rows} == {"55-Created", "55-Completed"}
    assert [r["text"] for r in rows] == ["✅ APP-1 · Demo", "🆕 APP-1 · Demo"]
    bug = dict(issue, fields=dict(issue["fields"], issuetype={"name": "Bug"}))
    texts = [r["text"] for r in run("jira", since=START, asOf=cutoff, baseUrl="https://example.atlassian.net",
                                    sharedIssueIds=["55"], statusCategories={"1": "new", "2": "done", "3": "done"},
                                    issues=[bug])]
    assert texts == ["✅ 🔧 APP-1 · Demo", "🆕 🔧 APP-1 · Demo"]
    assert all(r["url"] == "https://example.atlassian.net/browse/APP-1" for r in rows)


def write_args():
    return dict(document={"documentId": "doc", "revisionId": "r3", "body": {"content": [
                {"startIndex": 1, "endIndex": 2, "paragraph": {}}]}}, documentId="doc",
                seriesId="a", originalStart=START, meetingLabel="Team meeting",
                group="discussion", sectionLabel="Discussion", rows=[{"id": "task", "text": "📅 Decide"}])


def test_conditional_edits_utf16_and_retry():
    args = write_args()
    plan = run("docs", **args)
    assert plan["writeControl"] == {"requiredRevisionId": "r3"}
    ranges = [r["createNamedRange"] for r in plan["requests"] if "createNamedRange" in r]
    assert len(ranges) == 3
    assert ranges[-1]["range"]["endIndex"] - ranges[-1]["range"]["startIndex"] == len("• 📅 Decide") + 1
    args["document"]["namedRanges"] = {r["name"]: {"namedRanges": [{"ranges": [r["range"]]}]} for r in ranges}
    assert run("docs", **args)["requests"] == []
    args["document"]["body"]["content"] = [{"startIndex": 1, "endIndex": 14, "paragraph": {}},
        {"startIndex": 14, "endIndex": 25, "paragraph": {}}, {"startIndex": 25, "endIndex": 42, "paragraph": {}}]
    args["rows"].append({"id": "other", "text": "Next item"})
    second = run("docs", **args)["requests"][0]["insertText"]
    assert second == {"location": {"index": 25}, "text": "• Next item\n"}


def test_skip_and_empty_jira_recap():
    args = write_args()
    args["rows"] = []
    assert run("docs", **args)["requests"] == []
    args.update(group="jira", sectionLabel="Jira activity since Friday")
    assert "Jira activity since Friday" in run("docs", **args)["requests"][0]["insertText"]["text"]


@pytest.mark.parametrize("row", [{"id": "t", "text": "See /Users/example/private"},
                                 {"id": "t", "text": "two\nlines"},
                                 {"id": "t", "text": "link", "url": "http://example.org"}])
def test_unsafe_external_text_is_rejected(row):
    args = write_args()
    args["rows"] = [row]
    result = subprocess.run([sys.executable, str(SCRIPT), "docs"], input=json.dumps(args),
                            text=True, capture_output=True)
    assert result.returncode == 2 and not result.stdout


def test_jira_reader_pages_and_checks_the_actual_issue(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    from agenda_jira import collect
    requests = []
    issue = {"id": "123", "key": "TEAM-1", "fields": {"summary": "Review", "created": START}}
    def read(endpoint, params=None):
        requests.append((endpoint, dict(params or {})))
        if endpoint == "myself":
            return {"timeZone": "America/New_York"}
        if endpoint == "status":
            return [{"id": "1", "statusCategory": {"key": "new"}}, {"id": "2", "statusCategory": {"key": "done"}}]
        if endpoint == "search/jql":
            if params.get("nextPageToken"):
                return {"issues": [dict(issue, id="124", key="TEAM-2")]}
            return {"issues": [issue], "nextPageToken": "page2"}
        if endpoint == "user/viewissue/search":
            return [{"accountId": "person", "active": True}] if params["issueKey"] == "TEAM-1" else []
        if endpoint == "issue/TEAM-1/changelog":
            history = {"created": START, "items": [{"field": "status", "from": "1", "to": "2"}]}
            return {"startAt": params["startAt"], "values": [history], "total": 2}
        pytest.fail(endpoint)
    result = collect(read, ["TEAM"], "person", "https://example.atlassian.net", START, "2026-03-10T12:00:00Z")
    assert result["coverage"] == "limited"
    assert {r["id"] for r in result["rows"]} == {"123-Created", "123-Completed"}
    searches = [p for e, p in requests if e == "search/jql"]
    assert len(searches) == 2 and 'project in ("TEAM")' in searches[0]["jql"]
    assert [p["startAt"] for e, p in requests if e.endswith("/changelog")] == [0, 1]


@pytest.mark.parametrize("native", [False, True])
def test_docs_tab_reads_and_ambiguous_tabs(native):
    args = write_args()
    doc = args["document"]
    content = {"body": doc.pop("body"), "namedRanges": None}
    tab = {"documentTab": content} if native else content
    doc["tabs"] = [tab]
    assert run("docs", **args)["writeControl"] == {"requiredRevisionId": "r3"}
    doc["tabs"].append(tab)
    result = subprocess.run([sys.executable, str(SCRIPT), "docs"], input=json.dumps(args),
                            text=True, capture_output=True)
    assert result.returncode == 2 and not result.stdout


HOME = "https://example.slack.com/docs/T1/F1"


def dot(key):
    return f"[·]({HOME}#agenda-{key})"


def canvas_args(markdown="", mapping=None, **changes):
    args = dict(canvas={"canvas_id": "F1", "markdown_content": markdown,
                        "section_id_mapping": mapping if mapping is not None else {}},
                canvasId="F1", canvasUrl=HOME, seriesId="a", originalStart=START, meetingLabel="Team meeting",
                group="discussion", sectionLabel="Discussion", rows=[{"id": "task", "text": "📅 Decide"}])
    args.update(changes)
    return args


def canvas_run(operation, data, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), operation], input=json.dumps(data),
                          text=True, capture_output=True, env=env)


def apply(args, plan):
    """Apply a plan the way Slack does, keeping every existing block id and text unchanged.

    Each paragraph of an operation becomes its own new block, so a heading and the list under it are
    separate blocks. An append (insert_after) puts the new blocks directly after the anchor block, an
    append with no section at the end, and a prepend directly before the anchor.
    """
    items = list(args["canvas"]["section_id_mapping"].items())
    for number, op in enumerate(plan["operations"]):
        new = [(f"s-new-{len(items)}-{number}-{part}", value)
               for part, value in enumerate(op["content"].split("\n\n"))]
        ids = [k for k, _ in items]
        if "section_id" not in op:
            at = len(items)
        elif op["edit_type"] == "append":
            at = ids.index(op["section_id"]) + 1
        else:
            at = ids.index(op["section_id"])
        items[at:at] = new
    mapping = dict(items)
    return dict(args, canvas={"canvas_id": "F1", "markdown_content": "\n\n".join(mapping.values()),
                              "section_id_mapping": mapping})


ALL_PLANS = []


def plan_of(args):
    plan = run("canvas", **args)
    ALL_PLANS.append(plan)
    return plan


def keys_for(group="discussion", row="task"):
    sys.path.insert(0, str(SCRIPT.parent))
    from meeting_agenda import anchor
    meeting = anchor("a", "2026-03-09T13:00:00+00:00")
    section = anchor(meeting, group)
    return [name[len("agenda_"):][:32] for name in (meeting, section, anchor(section, row))]


def test_canvas_new_plan_then_rerun_is_empty_and_keys_match_docs():
    args = canvas_args()
    plan = plan_of(args)
    meeting, section, row = keys_for()
    assert plan["keys"] == [row] and plan["conflicts"] == [] and plan["warnings"] == []
    assert plan["operations"] == [{"edit_type": "append", "content":
        f"## Team meeting {dot(meeting)}\n\n### Discussion {dot(section)}\n\n"
        f"- 📅 Decide {dot(row)}"}]
    assert "[agenda:" not in plan["operations"][0]["content"]
    docs = run("docs", **write_args())
    names = [r["createNamedRange"]["name"] for r in docs["requests"] if "createNamedRange" in r]
    assert [n[len("agenda_"):][:32] for n in names] == [meeting, section, row]
    again = plan_of(apply(args, plan))
    assert again["operations"] == [] and again["status"] == "already present"


def test_canvas_first_meeting_is_anchored_to_the_last_section():
    intro = "# Agenda\n\nShared notes.\n\nA closing line."
    mapping = {"t": "# Agenda", "z": "A closing line.", "b": "Shared notes."}
    plan = plan_of(canvas_args(intro, mapping))
    assert [(op["edit_type"], op["section_id"]) for op in plan["operations"]] == [("append", "z")]


def test_canvas_existing_section_appends_new_list_and_meeting_without_section():
    meeting, section, row = keys_for()
    head = f"## Team meeting [agenda:{meeting}]"
    sect = f"### Discussion [agenda:{section}]"
    listing = f"- 📅 Decide [agenda:{row}]"
    mapping = {"s1": head, "s2": sect, "s3": listing}
    args = canvas_args("\n\n".join(mapping.values()), mapping,
                       rows=[{"id": "task", "text": "📅 Decide"},
                             {"id": "other", "text": "Read [draft]", "url": "https://example.org/x"}])
    plan = plan_of(args)
    other = keys_for(row="other")[2]
    assert plan["operations"] == [{"edit_type": "append", "section_id": "s3", "content":
                                   f"- [Read \\[draft\\]](https://example.org/x) {dot(other)}"}]
    jira = plan_of(canvas_args(head, {"s1": head}, group="jira", sectionLabel="Jira", rows=[]))
    jira_section = keys_for(group="jira")[1]
    assert jira["operations"] == [{"edit_type": "append", "section_id": "s1",
                                   "content": f"### Jira {dot(jira_section)}"}]
    assert jira["keys"] == []


def test_canvas_newer_meeting_is_prepended_above_older_ones():
    older = "## Earlier meeting [agenda:" + "0" * 32 + "]"
    mapping = {"title": "Agenda notes", "s1": older, "s2": "- something"}
    plan = plan_of(canvas_args("\n\n".join(mapping.values()), mapping))
    assert plan["operations"][0]["edit_type"] == "prepend"
    assert plan["operations"][0]["section_id"] == "s1"


def test_canvas_reworded_row_counts_and_conflicts_and_warnings():
    meeting, section, row = keys_for()
    mapping = {"s1": f"## Team meeting [agenda:{meeting}]", "s2": f"### Discussion [agenda:{section}]",
               "s3": f"- Decide this week (reworded) [agenda:{row}]\n- copy \\[agenda:{row}\\]",
               "s4": "- odd [agenda:NOT-HEX] and [agenda:abc]"}
    plan = plan_of(canvas_args("\n\n".join(mapping.values()), mapping))
    assert plan["operations"] == [] and plan["status"] == "already present"
    assert plan["conflicts"] == [{"key": row, "count": 2}]
    assert plan["warnings"] == ["NOT-HEX", "abc"]


def test_canvas_hidden_keys_anchor_count_and_mix_with_legacy_tags():
    meeting, section, row = keys_for()
    head, sect = f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}"
    mapping = {"s1": head, "s2": sect, "s3": f"- 📅 Decide (reworded) {dot(row)}"}
    args = canvas_args("\n\n".join(mapping.values()), mapping,
                       rows=[{"id": "task", "text": "📅 Decide"}, {"id": "new", "text": "Next"}])
    plan = plan_of(args)
    new = keys_for(row="new")[2]
    assert plan["operations"] == [{"edit_type": "append", "section_id": "s3", "content": f"- Next {dot(new)}"}]
    assert plan["conflicts"] == []
    both = dict(mapping, s4=f"- copy [agenda:{row}]")
    mixed = plan_of(canvas_args("\n\n".join(both.values()), both))
    assert mixed["operations"] == [] and mixed["conflicts"] == [{"key": row, "count": 2}]
    # The key counts only as the whole fragment of a link target, never as loose text.
    loose = {"s1": head, "s2": sect, "s3": f"- see #agenda-{row} or https://example.org/#agenda-{row}x"}
    assert plan_of(canvas_args("\n\n".join(loose.values()), loose))["keys"] == [row]
    older = f"## Earlier {dot('0' * 32)}"
    top = plan_of(canvas_args(older, {"t": "# Agenda", "s1": older}))
    assert (top["operations"][0]["edit_type"], top["operations"][0]["section_id"]) == ("prepend", "s1")
    verify = run("canvas-verify", canvasId="F1", keys=[row, new], canvas={
        "canvas_id": "F1", "markdown_content": "\n\n".join(mapping.values()), "section_id_mapping": {}})
    assert verify == {"verified": [row], "duplicated": [], "missing": [new]}
    for bad in (dict(canvasUrl="http://example.org/x"), dict(canvasUrl=HOME + "#top"),
                dict(rows=[{"id": "t", "text": "x #agenda-" + "1" * 32}]),
                dict(rows=[{"id": "t", "text": "x", "url": "https://example.org/#agenda-" + "1" * 32}])):
        assert canvas_run("canvas", canvas_args(**bad)).returncode == 2


def test_canvas_ambiguous_anchor_and_identity_exit_2():
    meeting, section, _ = keys_for()
    sect = f"### Discussion [agenda:{section}]"
    mapping = {"s1": f"## Team meeting [agenda:{meeting}]", "s2": sect, "s3": sect}
    args = canvas_args("\n\n".join(mapping.values()), mapping)
    result = canvas_run("canvas", args)
    assert result.returncode == 2 and not result.stdout
    missing = canvas_args(sect, {})
    assert canvas_run("canvas", missing).returncode == 2
    assert canvas_run("canvas", canvas_args(canvasId="F2")).returncode == 2


@pytest.mark.parametrize("row", [{"id": "t", "text": "See /Users/example/private"},
                                 {"id": "t", "text": "two\nlines"},
                                 {"id": "t", "text": "fake [agenda:" + "1" * 32 + "]"},
                                 {"id": "t", "text": "link", "url": "http://example.org"},
                                 {"id": "t", "text": "link", "url": "https://example.org/[agenda:" + "3" * 32 + "]"},
                                 {"id": "", "text": "no id"}])
def test_canvas_unsafe_text_and_urls_are_rejected(row):
    result = canvas_run("canvas", canvas_args(rows=[row]))
    assert result.returncode == 2 and not result.stdout
    label = canvas_run("canvas", canvas_args(meetingLabel="M [agenda:" + "2" * 32 + "]"))
    assert label.returncode == 2
    twice = canvas_run("canvas", canvas_args(rows=[{"id": "a", "text": "one"}, {"id": "a", "text": "two"}]))
    assert twice.returncode == 2 and not twice.stdout


def test_canvas_plans_never_replace_or_delete():
    meeting, section, row = keys_for()
    head, sect = f"## Team meeting [agenda:{meeting}]", f"### Discussion [agenda:{section}]"
    older = "## Earlier [agenda:" + "0" * 32 + "]"
    inputs = [canvas_args(), canvas_args(head, {"s1": head}), canvas_args(older, {"s1": older}),
              canvas_args(head + sect, {"s1": head, "s2": sect}),
              canvas_args(head + sect, {"s1": head, "s2": sect}, rows=[], group="jira")]
    plans = ALL_PLANS + [plan_of(args) for args in inputs]
    assert sum(len(p["operations"]) for p in plans) >= 4
    for plan in plans:
        for op in plan["operations"]:
            assert op["edit_type"] in ("append", "prepend")


def test_canvas_verify_counts_each_tag():
    a, b, c = "a" * 32, "b" * 32, "c" * 32
    text = f"- one [agenda:{a}]\n- two [agenda:{b}]\n- two again [agenda:{b}]"
    canvas = {"canvas_id": "F1", "markdown_content": text, "section_id_mapping": {}}
    assert run("canvas-verify", canvasId="F1", canvas=canvas, keys=[a, b, c]) == {
        "verified": [a], "duplicated": [b], "missing": [c]}
    other = canvas_run("canvas-verify", {"canvasId": "F2", "canvas": canvas, "keys": [a]})
    assert other.returncode == 2 and not other.stdout


def test_canvas_lock_rules(tmp_path):
    import os
    env = dict(os.environ, RHIZE_AGENDA_LOCK_DIR=str(tmp_path / "locks"))
    acquire = canvas_run("canvas-lock", {"action": "acquire", "canvasId": "F1"}, env)
    assert acquire.returncode == 0
    token = json.loads(acquire.stdout)["token"]
    assert json.loads(acquire.stdout)["status"] == "acquired"
    lock, = (tmp_path / "locks").iterdir()
    assert lock.stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "locks").stat().st_mode & 0o777 == 0o700
    held = canvas_run("canvas-lock", {"action": "acquire", "canvasId": "F1"}, env)
    assert held.returncode == 3 and json.loads(held.stdout)["status"] == "held"
    other = canvas_run("canvas-lock", {"action": "acquire", "canvasId": "F2"}, env)
    assert other.returncode == 0
    wrong = canvas_run("canvas-lock", {"action": "release", "canvasId": "F1", "token": "x"}, env)
    assert wrong.returncode == 2
    fresh = canvas_run("canvas-lock", {"action": "break", "canvasId": "F1", "confirmStale": True}, env)
    assert fresh.returncode == 2
    release = canvas_run("canvas-lock", {"action": "release", "canvasId": "F1", "token": token}, env)
    assert json.loads(release.stdout) == {"status": "released"} and lock.exists() is False
    canvas_run("canvas-lock", {"action": "acquire", "canvasId": "F1"}, env)
    lock.write_text(json.dumps({"token": "t", "acquiredAt": "2026-01-01T00:00:00+00:00"}))
    unconfirmed = canvas_run("canvas-lock", {"action": "break", "canvasId": "F1"}, env)
    assert unconfirmed.returncode == 2
    stale = canvas_run("canvas-lock", {"action": "break", "canvasId": "F1", "confirmStale": True}, env)
    assert stale.returncode == 0 and not lock.exists()


def both_args(markdown="", mapping=None, discussion=None, jira=None, **changes):
    args = canvas_args(markdown, mapping, **changes)
    for key in ("group", "sectionLabel", "rows"):
        args.pop(key)
    args["sections"] = [
        {"group": "jira", "sectionLabel": "Jira", "rows": jira if jira is not None else
         [{"id": "55-Created", "text": "🆕 APP-1 · Demo", "url": "https://example.atlassian.net/browse/APP-1"}]},
        {"group": "discussion", "sectionLabel": "Discussion",
         "rows": discussion if discussion is not None else [{"id": "huddle:F1:abc", "text": "Check pricing"}]}]
    return args


def section_of(markdown, key):
    """The ### heading a key's row sits under, reading the canvas top to bottom."""
    current = None
    for text in markdown.splitlines():
        if text.startswith("### "):
            current = text[4:].split(" [")[0]
        elif f"#agenda-{key})" in text:
            return current
    return None


def test_canvas_sections_fresh_canvas_writes_both_discussion_first_and_rerun_is_empty():
    args = both_args()
    plan = plan_of(args)
    drow = keys_for(row="huddle:F1:abc")[2]
    jrow = keys_for(group="jira", row="55-Created")[2]
    assert plan["keys"] == [drow, jrow]
    assert plan["sections"] == [{"group": "discussion", "keys": [drow]}, {"group": "jira", "keys": [jrow]}]
    content, = [op["content"] for op in plan["operations"]]
    assert content.count("## Team meeting") == 1
    assert content.index("### Discussion") < content.index("### Jira")
    after = apply(args, plan)
    text = after["canvas"]["markdown_content"]
    assert section_of(text, drow) == "Discussion" and section_of(text, jrow) == "Jira"
    verify = run("canvas-verify", canvasId="F1", keys=plan["keys"], canvas=after["canvas"])
    assert verify == {"verified": [drow, jrow], "duplicated": [], "missing": []}
    again = plan_of(after)
    assert again["operations"] == [] and again["keys"] == [] and again["status"] == "already present"
    assert again["sections"] == [{"group": "discussion", "keys": []}, {"group": "jira", "keys": []}]


def test_canvas_sections_existing_manual_discussion_gets_rows_appended():
    meeting, dsect, old = keys_for()
    mapping = {"s1": f"## Team meeting {dot(meeting)}", "s2": f"### Discussion {dot(dsect)}",
               "s3": f"- 📅 Decide {dot(old)}"}
    args = both_args("\n\n".join(mapping.values()), mapping)
    plan = plan_of(args)
    drow = keys_for(row="huddle:F1:abc")[2]
    jsect, jrow = keys_for(group="jira", row="55-Created")[1:]
    assert plan["keys"] == [drow, jrow]
    assert plan["operations"][0] == {"edit_type": "append", "section_id": "s3",
                                     "content": f"- Check pricing {dot(drow)}"}
    assert plan["operations"][1]["section_id"] == "s1"
    assert plan["operations"][1]["content"].startswith(f"### Jira {dot(jsect)}")
    assert "Discussion" not in plan["operations"][1]["content"]
    after = apply(args, plan)
    text = after["canvas"]["markdown_content"]
    for key in (old, drow, jrow):
        assert text.count(f"#agenda-{key})") == 1
    assert section_of(text, drow) == "Discussion" and section_of(text, jrow) == "Jira"
    assert plan_of(after)["operations"] == []


def test_canvas_sections_jira_only_meeting_gains_discussion():
    meeting, jsect, jrow = keys_for(group="jira", row="55-Created")
    mapping = {"s1": f"## Team meeting {dot(meeting)}", "s2": f"### Jira {dot(jsect)}",
               "s3": f"- 🆕 APP-1 · Demo {dot(jrow)}"}
    args = both_args("\n\n".join(mapping.values()), mapping)
    plan = plan_of(args)
    dsect, drow = keys_for(row="huddle:F1:abc")[1:]
    assert plan["keys"] == [drow]
    assert plan["operations"] == [{"edit_type": "append", "section_id": "s1", "content":
                                   f"### Discussion {dot(dsect)}\n\n- Check pricing {dot(drow)}"}]
    after = apply(args, plan)
    text = after["canvas"]["markdown_content"]
    assert text.index("### Discussion") < text.index("### Jira")
    assert section_of(text, drow) == "Discussion" and section_of(text, jrow) == "Jira"
    assert plan_of(after)["operations"] == []


def test_canvas_sections_zero_discussion_rows_adds_no_discussion_heading():
    args = both_args(discussion=[], jira=[])
    plan = plan_of(args)
    content, = [op["content"] for op in plan["operations"]]
    assert "### Jira" in content and "Discussion" not in content and plan["keys"] == []
    after = apply(args, plan)
    assert plan_of(after)["operations"] == []
    only = plan_of(both_args(discussion=[], jira=[{"id": "1-Created", "text": "🆕 APP-2 · Two"}]))
    assert "Discussion" not in only["operations"][0]["content"]
    assert [s["group"] for s in only["sections"]] == ["discussion", "jira"]


def test_canvas_sections_reject_repeats_and_unknown_groups_single_group_unchanged():
    repeated = both_args()
    repeated["sections"].append(dict(repeated["sections"][0]))
    for bad in (repeated, dict(both_args(), sections=[]),
                dict(both_args(), sections=[{"group": "notes", "sectionLabel": "N", "rows": []}]),
                dict(both_args(), sections=[{"group": "jira", "sectionLabel": "J", "rows": [], "x": 1}]),
                both_args(discussion=[{"id": "d", "text": "fake [agenda:" + "1" * 32 + "]"}])):
        result = canvas_run("canvas", bad)
        assert result.returncode == 2 and not result.stdout
    assert "sections" not in plan_of(canvas_args())


# Slack canvas markdown: a backslash before one of these shows the character itself.
SPECIAL = "\\[]*_`~"


def rendered(label):
    """What Slack shows for a written label, failing if any special character would format."""
    shown, chars = [], iter(label)
    for ch in chars:
        if ch == "\\":
            nxt = next(chars)
            assert nxt in SPECIAL, label
            shown.append(nxt)
        else:
            assert ch not in SPECIAL, label
            shown.append(ch)
    return "".join(shown)


def read_back(markdown, doubled=False):
    """Read a canvas back the way the connector does: unescaped literals and `* ` bullets."""
    out = []
    for text in markdown.split("\n"):
        if text.startswith("- "):
            text = "* " + text[2:]
        out.append(re.sub(r"\\([\\\[\]*_`~])",
                          lambda m: "\\\\" if doubled and m.group(1) == "\\" else m.group(1), text))
    return "\n".join(out)


def read_back_canvas(args, doubled=False):
    mapping = {sid: read_back(value, doubled) for sid, value in args["canvas"]["section_id_mapping"].items()}
    return dict(args, canvas={"canvas_id": "F1", "markdown_content": "\n\n".join(mapping.values()),
                              "section_id_mapping": mapping})


TRICKY = ["*word*", "_word_", "**bold**", "__bold__", "`code`", "~~gone~~", "~lone~", "2*3*4",
          "snake_case_name", "a * b", "back \\ slash", "[x](https://example.org/y)",
          "*a* _b_ `c` ~d~ [e] \\f **g** __h__", "\\*already\\* escaped", "📅 Fix `cfg_*` ~~now~~"]


@pytest.mark.parametrize("title", TRICKY)
@pytest.mark.parametrize("url", [None, "https://example.org/x"])
def test_canvas_row_text_renders_literally(title, url):
    row = {"id": "task", "text": title, **({"url": url} if url else {})}
    plan = plan_of(canvas_args(rows=[row]))
    key = keys_for()[2]
    content = plan["operations"][0]["content"]
    line, = [text for text in content.split("\n") if f"#agenda-{key})" in text]
    tail = f" {dot(key)}"
    assert line.startswith("- ") and line.endswith(tail)
    body = line[2:-len(tail)]
    if url:
        assert body.startswith("[") and body.endswith(f"]({url})")
        body = body[1:-len(f"]({url})")]
    assert rendered(body) == title


def test_canvas_escapes_heading_labels_but_not_markup_or_markers():
    plan = plan_of(canvas_args(meetingLabel="Team_sync *weekly*", sectionLabel="Disc `x`",
                               rows=[{"id": "task", "text": "🆕 APP-1 · Fix *now*"}]))
    meeting, section, row = keys_for()
    assert plan["operations"][0]["content"] == (
        f"## Team\\_sync \\*weekly\\* {dot(meeting)}\n\n### Disc \\`x\\` {dot(section)}\n\n"
        f"- 🆕 APP-1 · Fix \\*now\\* {dot(row)}")


def test_canvas_newlines_never_start_a_line_and_jira_collapses_them():
    for text in ("two\nlines", "two\r\nlines", "two lines", "x\n## Fake heading", "x\n- [·](u#agenda-1)"):
        assert canvas_run("canvas", canvas_args(rows=[{"id": "t", "text": text}])).returncode == 2
    assert canvas_run("canvas", canvas_args(meetingLabel="M\n## x")).returncode == 2
    issue = {"id": "7", "key": "APP-7", "history": [],
             "fields": {"summary": "Fix\nthe *bug* ## now", "created": "2026-03-03T10:00:00Z"}}
    rows = run("jira", since="2026-03-02T00:00:00Z", asOf="2026-03-09T00:00:00Z", baseUrl="https://x.atlassian.net",
               statusCategories={}, sharedIssueIds=["7"], issues=[issue])
    assert rows[0]["text"] == "\U0001F195 APP-7 · Fix the *bug* ## now"
    plan = plan_of(canvas_args(rows=rows))
    content = plan["operations"][0]["content"]
    assert content.split("\n")[-1].startswith("- [\U0001F195 APP-7 · Fix the \\*bug\\* ## now](")
    assert content.count("\n## ") == 0 and content.count("\n### ") == 1


def test_canvas_text_cannot_forge_a_marker_or_heading():
    forged = "1" * 32
    for text in (f"x #agenda-{forged}", f"x [·](https://example.org/#agenda-{forged})", f"x [agenda:{forged}]",
                 f"x \\[agenda:{forged}\\]"):
        assert canvas_run("canvas", canvas_args(rows=[{"id": "t", "text": text}])).returncode == 2
    args = canvas_args(rows=[{"id": "task", "text": f"## Fake heading [·]({HOME}) #\\agenda-{forged}"}])
    plan = plan_of(args)
    content = plan["operations"][0]["content"]
    assert content.split("\n")[-1].startswith("- ## Fake heading \\[·\\](")
    for doubled in (False, True):
        after = read_back_canvas(apply(args, plan), doubled)
        verify = run("canvas-verify", canvasId="F1", keys=[forged, keys_for()[2]], canvas=after["canvas"])
        assert verify == {"verified": [keys_for()[2]], "duplicated": [], "missing": [forged]}


@pytest.mark.parametrize("doubled", [False, True])
def test_canvas_escaped_plan_verifies_against_unescaped_read_back(doubled):
    args = both_args(discussion=[{"id": "d1", "text": "*a* _b_ `c` ~~d~~ 2*3*4 \\ end"},
                                 {"id": "d2", "text": "Read [draft] __now__", "url": "https://example.org/x"}],
                     jira=[{"id": "9-Created", "text": "🆕 APP-9 · cfg_*_name", "url": "https://x.atlassian.net/browse/APP-9"}],
                     meetingLabel="Team_sync")
    plan = plan_of(args)
    after = read_back_canvas(apply(args, plan), doubled)
    text = after["canvas"]["markdown_content"]
    assert "* *a* _b_ `c` ~~d~~ 2*3*4" in text and "\\*" not in text
    verify = run("canvas-verify", canvasId="F1", keys=plan["keys"], canvas=after["canvas"])
    assert verify == {"verified": plan["keys"], "duplicated": [], "missing": []}
    again = plan_of(after)
    assert again["operations"] == [] and again["conflicts"] == [] and again["status"] == "already present"


def test_canvas_old_unescaped_row_is_recognised_by_key_not_duplicated():
    meeting, section, row = keys_for()
    mapping = {"s1": f"## Team_sync {dot(meeting)}", "s2": f"### Discussion {dot(section)}",
               "s3": f"* Fix *now* and 2*3*4 {dot(row)}"}
    args = canvas_args("\n\n".join(mapping.values()), mapping, meetingLabel="Team_sync",
                       rows=[{"id": "task", "text": "Fix *now* and 2*3*4"},
                             {"id": "new", "text": "Ship _it_"}])
    plan = plan_of(args)
    new = keys_for(row="new")[2]
    assert plan["keys"] == [new] and plan["conflicts"] == []
    assert plan["operations"] == [{"edit_type": "append", "section_id": "s3",
                                   "content": f"- Ship \\_it\\_ {dot(new)}"}]
    after = read_back_canvas(apply(args, plan))
    assert run("canvas-verify", canvasId="F1", keys=[row, new], canvas=after["canvas"]) == {
        "verified": [row, new], "duplicated": [], "missing": []}
    assert plan_of(after)["operations"] == []


# Appends to an existing section anchor on the section's last block, so new rows land below older ones.
def section_canvas(*blocks, **changes):
    mapping = {f"s{n}": value for n, value in enumerate(blocks, 1)}
    return canvas_args("\n\n".join(mapping.values()), mapping, **changes)


def row_order(args, keys):
    """Each key's position in the canvas's block order."""
    values = list(args["canvas"]["section_id_mapping"].values())
    return [next(i for i, v in enumerate(values) if f"#agenda-{k})" in v) for k in keys]


def test_canvas_append_anchors_on_last_list_block_and_keeps_older_rows_first():
    meeting, section, old = keys_for()
    jsect = keys_for(group="jira")[1]
    args = section_canvas(f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}",
                          f"* 📅 Decide {dot(old)}", f"### Jira {dot(jsect)}",
                          rows=[{"id": "task", "text": "📅 Decide"}, {"id": "second", "text": "Second"}])
    plan = plan_of(args)
    second = keys_for(row="second")[2]
    assert [(op["edit_type"], op["section_id"]) for op in plan["operations"]] == [("append", "s3")]
    assert plan["misplaced"] == [] and plan["placements"] == {second: section}
    after = apply(args, plan)
    third_args = dict(after, rows=args["rows"] + [{"id": "third", "text": "Third"}])
    third_plan = plan_of(third_args)
    third = keys_for(row="third")[2]
    final = apply(third_args, third_plan)
    order = row_order(final, [old, second, third])
    assert order == sorted(order) and len(set(order)) == 3
    text = final["canvas"]["markdown_content"]
    assert all(section_of(text, k) == "Discussion" for k in (old, second, third))
    assert text.index(f"#agenda-{third})") < text.index("### Jira")
    verify = run("canvas-verify", canvasId="F1", keys=[second, third], canvas=final["canvas"],
                 placements={**plan["placements"], **third_plan["placements"]})
    assert verify == {"verified": [second, third], "duplicated": [], "missing": [], "misplaced": []}
    assert plan_of(dict(final, rows=third_args["rows"]))["operations"] == []


def test_canvas_append_anchors_after_a_persons_unmarked_bullets():
    meeting, section, old = keys_for()
    args = section_canvas(f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}",
                          f"* 📅 Decide {dot(old)}", "* my own note, no marker",
                          "A loose line someone typed.",
                          f"## Earlier meeting {dot('0' * 32)}",
                          rows=[{"id": "task", "text": "📅 Decide"}, {"id": "new", "text": "Next"}])
    plan = plan_of(args)
    assert [op["section_id"] for op in plan["operations"]] == ["s5"]
    new = keys_for(row="new")[2]
    order = row_order(apply(args, plan), [old, new])
    assert order[0] < order[1]


def test_canvas_adjacent_list_blocks_are_one_section():
    meeting, section, old = keys_for()
    other = keys_for(row="other")[2]
    blocks = (f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}",
              f"* 📅 Decide {dot(old)}", f"* Other {dot(other)}")
    rows = [{"id": "task", "text": "📅 Decide"}, {"id": "other", "text": "Other"}]
    again = plan_of(section_canvas(*blocks, rows=rows))
    assert again["operations"] == [] and again["misplaced"] == [] and again["status"] == "already present"
    plan = plan_of(section_canvas(*blocks, rows=rows + [{"id": "new", "text": "New"}]))
    assert [op["section_id"] for op in plan["operations"]] == ["s4"] and plan["misplaced"] == []


@pytest.mark.parametrize("closing", [f"### Jira {dot('1' * 32)}", f"## Earlier meeting {dot('0' * 32)}", None])
def test_canvas_empty_section_anchors_on_its_heading(closing):
    meeting, section, _ = keys_for()
    blocks = [f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}"] + ([closing] if closing else [])
    plan = plan_of(section_canvas(*blocks))
    assert [(op["edit_type"], op["section_id"]) for op in plan["operations"]] == [("append", "s2")]


def test_canvas_duplicate_marked_section_headings_are_refused():
    meeting, section, old = keys_for()
    for blocks in ([f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}", f"* x {dot(old)}",
                    f"### Discussion again {dot(section)}"],
                   [f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}",
                    f"## Other meeting {dot('0' * 32)}", f"### Discussion {dot(section)}"]):
        result = canvas_run("canvas", section_canvas(*blocks, rows=[{"id": "new", "text": "New"}]))
        assert result.returncode == 2 and not result.stdout


def test_canvas_key_under_another_heading_is_flagged_not_added_or_moved():
    meeting, section, old = keys_for()
    jsect = keys_for(group="jira")[1]
    rows = [{"id": "task", "text": "📅 Decide"}, {"id": "new", "text": "New"}]
    new = keys_for(row="new")[2]
    args = section_canvas(f"## Team meeting {dot(meeting)}", f"### Discussion {dot(section)}",
                          f"### Jira {dot(jsect)}", f"* 📅 Decide {dot(old)}", rows=rows)
    plan = plan_of(args)
    assert plan["misplaced"] == [{"key": old, "group": "discussion"}]
    assert plan["keys"] == [new] and plan["conflicts"] == []
    assert plan["operations"] == [{"edit_type": "append", "section_id": "s2", "content": f"- New {dot(new)}"}]
    after = apply(args, plan)
    text = after["canvas"]["markdown_content"]
    assert text.count(f"#agenda-{old})") == 1 and section_of(text, old) == "Jira"
    assert section_of(text, new) == "Discussion"
    # With no Discussion section yet, a row already under Jira is still not copied into the new one.
    absent = section_canvas(f"## Team meeting {dot(meeting)}", f"### Jira {dot(jsect)}",
                            f"* 📅 Decide {dot(old)}", rows=rows)
    fresh = plan_of(absent)
    assert fresh["misplaced"] == [{"key": old, "group": "discussion"}] and fresh["keys"] == [new]
    assert f"#agenda-{old})" not in fresh["operations"][0]["content"]


def test_canvas_verify_reports_misplaced_only_with_placements():
    meeting, section, old = keys_for()
    jsect = keys_for(group="jira")[1]
    new = keys_for(row="new")[2]
    blocks = {"s1": f"## Team meeting {dot(meeting)}", "s2": f"### Discussion {dot(section)}",
              "s3": f"* Old {dot(old)}", "s4": f"### Jira {dot(jsect)}", "s5": f"* New {dot(new)}"}
    canvas = {"canvas_id": "F1", "markdown_content": "\n\n".join(blocks.values()), "section_id_mapping": blocks}
    gone = "c" * 32
    plain = run("canvas-verify", canvasId="F1", canvas=canvas, keys=[old, new, gone])
    assert plain == {"verified": [old, new], "duplicated": [], "missing": [gone]}
    placed = run("canvas-verify", canvasId="F1", canvas=canvas, keys=[old, new, gone],
                 placements={old: section, new: section, gone: section})
    assert placed == {"verified": [old], "duplicated": [], "missing": [gone], "misplaced": [new]}
    assert run("canvas-verify", canvasId="F1", canvas=canvas, keys=[new], placements={new: jsect})["misplaced"] == []
    # A key whose expected heading is gone or duplicated cannot be confirmed in place.
    nohead = dict(canvas, section_id_mapping={k: v for k, v in blocks.items() if k != "s2"})
    assert run("canvas-verify", canvasId="F1", canvas=nohead, keys=[old],
               placements={old: section})["misplaced"] == [old]
    twice = dict(canvas, section_id_mapping=dict(blocks, s6=f"### Discussion {dot(section)}"))
    assert run("canvas-verify", canvasId="F1", canvas=twice, keys=[old],
               placements={old: section})["misplaced"] == [old]
    for bad in ({old: "x"}, {}, [old]):
        result = canvas_run("canvas-verify", {"canvasId": "F1", "canvas": canvas, "keys": [old], "placements": bad})
        assert result.returncode == 2 and not result.stdout
