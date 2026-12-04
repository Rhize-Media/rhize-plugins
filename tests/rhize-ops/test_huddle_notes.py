import json
from pathlib import Path
import subprocess
import sys

SCRIPT = Path(__file__).resolve().parents[2] / "rhize-ops/scripts/huddle_notes.py"
NOW = "2026-12-01T10:00:00-05:00"
A, B, C = "U01AAAAAAAA", "U02BBBBBBBB", "U03CCCCCCCC"
DM = "D0AAAAAAAAA"
TEAM = "C0TEAMCHAN1"


def call(operation, data):
    return subprocess.run([sys.executable, str(SCRIPT), operation], input=json.dumps(data),
                          text=True, capture_output=True)


def run(operation, **data):
    result = call(operation, data)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def title(*people):
    return "Huddle AI notes & transcript: 11/30/26 with " + " and ".join(f"<@{p}>" for p in people)


def result(file_id, name, date="2026-11-30T15:00:00Z", channel=None):
    row = {"fileId": file_id, "title": name, "date": date}
    if channel:
        row["channelId"] = channel
    return row


def select(sources, results, **extra):
    return run("select", sources=sources, now=NOW, results=results, **extra)


def ids(output):
    return [c["fileId"] for c in output["candidates"]]


def test_select_by_channel():
    out = select([{"label": "Team", "channelId": TEAM}],
                 [result("F1", title(A, B), channel=TEAM), result("F2", title(A, B), channel="C0OTHERCHAN")])
    assert out == {"candidates": [{"fileId": "F1", "label": "Team", "date": "2026-11-30T15:00:00+00:00",
                                   "matchedBy": "channel"}], "rejected": 1}


def test_select_by_exact_participant_set_rejects_subset_and_superset():
    sources = [{"label": "Pair", "participantSlackUserIds": [A, B]}]
    out = select(sources, [result("F1", title(B, A)), result("F2", title(A)),
                           result("F3", title(A, B, C)), result("F4", "Huddle AI notes with nobody")])
    assert ids(out) == ["F1"] and out["candidates"][0]["matchedBy"] == "participants"
    assert out["rejected"] == 3


def test_select_source_with_both_requires_both():
    sources = [{"label": "Pair DM", "channelId": DM, "participantSlackUserIds": [A, B]}]
    out = select(sources, [result("F1", title(A, B), channel=DM), result("F2", title(A, B), channel=TEAM),
                           result("F3", title(A, C), channel=DM), result("F4", title(A, B))])
    assert ids(out) == ["F1"] and out["candidates"][0]["matchedBy"] == "both"
    assert out["rejected"] == 3


def test_select_lookback_window_and_title():
    sources = [{"label": "Team", "channelId": TEAM}]
    out = select(sources, [result("F1", title(A, B), date="2026-11-20T15:00:00Z", channel=TEAM),
                           result("F2", "Weekly notes", channel=TEAM),
                           result("F3", title(A, B), date="2026-12-02T15:00:00Z", channel=TEAM),
                           result("F4", "huddle ai NOTES: sync", date="2026-11-25", channel=TEAM)],
                 lookbackDays=7)
    assert ids(out) == ["F4"] and out["candidates"][0]["date"] == "2026-11-25"
    assert out["rejected"] == 3
    assert ids(select(sources, [result("F1", title(A, B), date="2026-11-20T15:00:00Z", channel=TEAM)],
                      lookbackDays=14)) == ["F1"]


def test_select_newest_first_dedupe_unix_seconds_and_config_order():
    sources = [{"label": "First", "channelId": TEAM}, {"label": "Second", "participantSlackUserIds": [A, B]}]
    out = select(sources, [result("F1", title(A, B), date="2026-11-28T10:00:00-05:00"),
                           result("F2", title(A, B), date="1796137200", channel=TEAM),
                           result("F1", title(A, B), date="2026-11-28T10:00:00-05:00"),
                           result("F3", title(A, B), date=1795737600, channel=TEAM)])
    assert ids(out) == ["F2", "F1", "F3"]
    assert [c["label"] for c in out["candidates"]] == ["First", "Second", "First"]
    assert out["candidates"][0]["date"] == "2026-12-01T15:00:00+00:00"
    assert out["rejected"] == 0


def test_select_html_escaped_mentions():
    escaped = f"Huddle AI notes with &lt;@{A}&gt; and &lt;@{B}|jo&gt;"
    out = select([{"label": "Pair", "participantSlackUserIds": [A, B]}], [result("F1", escaped)])
    assert ids(out) == ["F1"]


def test_select_bad_input_exits_2():
    good = {"label": "Team", "channelId": TEAM}
    for data in ({"sources": [{"label": "Nothing"}], "now": NOW, "results": []},
                 {"sources": [{"label": "Bad", "channelId": "team"}], "now": NOW, "results": []},
                 {"sources": [good], "now": "2026-12-01T10:00:00", "results": []},
                 {"sources": [good], "now": NOW, "results": [], "lookbackDays": 0},
                 {"sources": [good], "now": NOW, "results": [result("F1", title(A, B), date="2026-11-30T10:00:00")]}):
        out = call("select", data)
        assert out.returncode == 2 and not out.stdout and len(out.stderr.strip().splitlines()) == 1


CANVAS = "\n".join([
    f"# :headphones: Huddle AI notes & transcript: 11/30/26 with <@{A}> and <@{B}>",
    "",
    f"Notes from a huddle. [View huddle in channel](https://example.slack.com/archives/{DM}/p1796049319503549)",
    "",
    "## Summary",
    f"- Agreed to renew the office lease for one more year. <@{C}> to confirm the price. [12:30]",
    "- Pricing change stays open until the numbers are in. [44:07]",
    "",
    "![F0TTTTTTTTT](https://example.slack.com/files/USLACKBOT/F0TTTTTTTTT/huddle_transcript)",
])


def parse(sources, body=CANVAS):
    return call("parse", {"canvas": {"canvas_id": "F0CANVAS001", "markdown_content": body}, "sources": sources})


def test_parse_happy_path():
    out = parse([{"label": "Pair DM", "channelId": DM, "participantSlackUserIds": [B, A]}])
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == {
        "canvasId": "F0CANVAS001", "label": "Pair DM", "matchedBy": "both", "channelId": DM,
        "messageTs": "1796049319.503549",
        "permalink": f"https://example.slack.com/archives/{DM}/p1796049319503549",
        "participants": [A, B], "transcriptFileId": "F0TTTTTTTTT"}


def test_parse_participants_come_from_heading_only():
    out = parse([{"label": "Pair", "participantSlackUserIds": [A, B]}])
    assert json.loads(out.stdout)["matchedBy"] == "participants"


def test_parse_rejects_unconfigured_channel():
    out = parse([{"label": "Team", "channelId": TEAM}])
    assert out.returncode == 2 and not out.stdout


def test_parse_rejects_both_source_when_people_differ():
    out = parse([{"label": "Pair DM", "channelId": DM, "participantSlackUserIds": [A, C]}])
    assert out.returncode == 2 and not out.stdout


def test_parse_missing_permalink_or_title_exits_2():
    sources = [{"label": "Pair DM", "channelId": DM}]
    no_link = CANVAS.replace(f"https://example.slack.com/archives/{DM}/p1796049319503549", "")
    assert parse(sources, no_link).returncode == 2
    assert parse(sources, CANVAS.replace("Huddle AI notes", "Meeting notes")).returncode == 2
    out = parse(sources, CANVAS.replace("![F0TTTTTTTTT](https://example.slack.com/files/USLACKBOT/F0TTTTTTTTT/huddle_transcript)", ""))
    assert json.loads(out.stdout)["transcriptFileId"] is None


def test_parse_ignores_links_quoted_in_the_notes_body():
    quoted = f"- See https://example.slack.com/archives/{TEAM}/p1796000000000001 for context. [01:00]"
    lines = CANVAS.splitlines()
    before = "\n".join(lines[:2] + [quoted] + lines[2:])
    out = parse([{"label": "Team", "channelId": TEAM}], before)
    assert out.returncode == 2 and not out.stdout
    ok = parse([{"label": "Pair DM", "channelId": DM}], before)
    assert ok.returncode == 0 and json.loads(ok.stdout)["channelId"] == DM
    unlabelled = before.replace("[View huddle in channel](", "(")
    assert parse([{"label": "Pair DM", "channelId": DM}], unlabelled).returncode == 2
    twice = before + f"\n[View huddle in channel](https://example.slack.com/archives/{TEAM}/p1796000000000002)"
    assert parse([{"label": "Team", "channelId": TEAM}], twice).returncode == 2


def test_parse_checks_the_expected_channel():
    sources = [{"label": "Pair", "participantSlackUserIds": [A, B]}]
    data = {"canvas": {"canvas_id": "F0CANVAS001", "markdown_content": CANVAS}, "sources": sources}
    assert call("parse", dict(data, expectedChannelId=DM)).returncode == 0
    assert call("parse", dict(data, expectedChannelId=TEAM)).returncode == 2
