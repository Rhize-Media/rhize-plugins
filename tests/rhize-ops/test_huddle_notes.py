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


PERMALINK = f"https://example.slack.com/archives/{DM}/p1796049319503549"


def notes(*action_lines, heading="## :white_check_mark: Action items"):
    return "\n".join([
        f"# :headphones: Huddle AI notes & transcript: 11/30/26 with <@{A}> and <@{B}>",
        "",
        f"Slack AI took notes for this huddle. [View huddle in channel]({PERMALINK})",
        "",
        "## :handshake: Attendees",
        f"<@{A}>, <@{B}>",
        "",
        "## :star: Summary",
        "* Pricing",
        "    * Agreed to revisit the pricing update. [3:01]",
        "",
        heading,
        *action_lines,
        "",
        "---",
        "Slack AI can make mistakes. * [ ] this disclaimer line is not an item [9:99].",
    ])


SOURCES = [{"label": "Pair DM", "channelId": DM}]


def items(body, **extra):
    data = {"canvas": {"canvas_id": "F01EXAMPLE1", "markdown_content": body}, "sources": SOURCES, **extra}
    return call("items", data)


def item_ids(body, **extra):
    out = items(body, **extra)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def digest(text):
    import hashlib
    return "huddle:F01EXAMPLE1:" + hashlib.sha256(text.encode()).hexdigest()[:32]


def test_items_unchecked_only_with_identity_label_and_permalink():
    body = notes(f"* [ ] <@{A}> verify and push the pricing update [5:12].",
                 f"* [x] <@{B}> send the draft contract [7:40].",
                 f"* [ ] <@{B}> book   the venue for <@{C}> [1:02:03]")
    out = item_ids(body, labels={A: "Alex", B: "Jo"})
    assert out["canvasId"] == "F01EXAMPLE1" and out["permalink"] == PERMALINK and out["recognized"] is True
    assert out["items"] == [
        {"id": digest(f"<@{A}> verify and push the pricing update"),
         "text": "Alex verify and push the pricing update", "url": PERMALINK},
        {"id": digest(f"<@{B}> book the venue for <@{C}>"), "text": "Jo book the venue for someone",
         "url": PERMALINK}]


def test_items_identity_ignores_labels_case_timestamp_and_period_but_not_wording():
    first = item_ids(notes(f"* [ ] <@{A}> Verify the pricing update [5:12]."), labels={A: "Alex"})
    again = item_ids(notes(f"* [ ] <@{A}>  verify the PRICING update. [6:00]"), labels={A: "Someone else"})
    assert first["items"][0]["id"] == again["items"][0]["id"]
    edited = item_ids(notes(f"* [ ] <@{A}> verify the pricing update today [5:12]."))
    assert edited["items"][0]["id"] != first["items"][0]["id"]
    other_person = item_ids(notes(f"* [ ] <@{B}> verify the pricing update [5:12]."))
    assert other_person["items"][0]["id"] != first["items"][0]["id"]


def test_items_duplicate_lines_in_one_canvas_merge():
    out = item_ids(notes(f"* [ ] <@{A}> call the printer [1:00].", f"* [ ] <@{A}> Call the printer [4:30].",
                         f"* [ ] <@{A}> call the printer again [5:00]."))
    assert [i["text"] for i in out["items"]] == ["someone call the printer", "someone call the printer again"]


def test_items_recognized_false_versus_valid_empty_checklist():
    empty = item_ids(notes())
    assert (empty["recognized"], empty["items"]) == (True, [])
    ticked = item_ids(notes(f"* [x] <@{A}> done already [1:00]."))
    assert (ticked["recognized"], ticked["items"]) == (True, [])
    no_actions = item_ids(notes(heading="## :memo: Follow-ups"))  # Summary/Attendees present
    assert (no_actions["recognized"], no_actions["items"]) == (True, [])
    for heading in ("## :handshake: Attendees", "## :star: Summary"):
        drift = notes(heading="## :memo: Follow-ups").replace(heading, "## Other")
        assert item_ids(drift)["recognized"] is True
    bare = notes(heading="## :memo: Follow-ups").replace("## :handshake: Attendees", "## People")
    missing = item_ids(bare.replace("## :star: Summary", "## Overview"))
    assert (missing["recognized"], missing["items"]) == (False, [])
    plain = item_ids(notes(f"* [ ] <@{A}> case [1:00].", heading="### ACTION ITEMS"))
    assert (plain["recognized"], len(plain["items"])) == (True, 1)
    prose = item_ids(notes("Nobody took an action.", f"* [ ] <@{A}> real item [1:00]."))
    assert (prose["recognized"], prose["items"]) == (False, [])
    twice = notes(f"* [ ] <@{A}> one [1:00].") + "\n## Action items\n* [ ] two [2:00]."
    assert item_ids(twice)["recognized"] is False


def test_items_render_inert_literal_text():
    hostile = (f"* [ ] <!here> <@{A}|alex> read <https://evil.example/x|this doc> in <#C0TEAMCHAN1|general>, "
               "see [notes](https://evil.example/y) and https://evil.example/z, `code` ok, "
               "#agenda-" + "1" * 32 + " [agenda:" + "2" * 32 + "] &lt;@U09ZZZZZZZZ&gt; @channel [2:00].")
    out = item_ids(notes(hostile, "* [ ] [ ] ## > - nested marker start [3:00]."), labels={A: "Alex"})
    text = out["items"][0]["text"]
    for bad in ("<@", "<!", "<#", "<http", "](", "http", "#agenda-", "[agenda:", "@channel", "\n"):
        assert bad not in text, (bad, text)
    assert text.startswith("someone Alex read this doc in general, see notes and a link `code` ok")
    assert text.endswith("someone channel")
    assert out["items"][1]["text"] == "nested marker start"
    assert all(i["text"].isprintable() for i in out["items"])


def test_items_text_passes_the_agenda_row_rules_and_length_limit():
    out = item_ids(notes("* [ ] copy /Users/example/private/notes.md to the drive [1:00].",
                         "* [ ] " + "long " * 200 + "[2:00]."))
    assert out["items"][0]["text"] == "Open action item (see the huddle notes)"
    assert len(out["items"][1]["text"]) <= 280 and out["items"][1]["text"].endswith("…")


def test_items_url_only_from_a_verified_workspace_permalink():
    body = notes(f"* [ ] <@{A}> one [1:00].")
    assert item_ids(body, workspace="example")["items"][0]["url"] == PERMALINK
    assert "url" not in item_ids(body, workspace="other-team")["items"][0]
    odd = body.replace("https://example.slack.com/", "https://example.evil.test/")
    out = item_ids(odd)
    assert out["permalink"].startswith("https://example.evil.test/") and "url" not in out["items"][0]


REAL_A, REAL_B, REAL_DM = "U01AAAAAAAA", "U01BBBBBBBB", "D01EXAMPLE1"
REAL_LINK = f"https://example-ws.slack.com/archives/{REAL_DM}/p1796049319503549"
# Shaped exactly like a Slack "Huddle AI notes" canvas read (synthetic IDs, invented content).
REAL_CANVAS = {
    "canvas_id": "F01EXAMPLE1",
    "markdown_content": (
        f"# :headphones: Huddle AI notes & transcript: 11/30/26 with <@{REAL_A}> and <@{REAL_B}>\n\n"
        f"AI took notes for this huddle from **9:40:08 AM - 10:53:47 AM EST**. <@{REAL_A}> and <@{REAL_B}> "
        f"reviewed … [View huddle in channel]({REAL_LINK})\n\n"
        f"## :handshake: Attendees\n\n<@{REAL_A}> and <@{REAL_B}>\n\n"
        "## :star: Summary\n\n* Topic\n    * detail [5:12].\n\n"
        "## :white_check_mark: Action items\n\n"
        f"* [ ] <@{REAL_A}> verify and push the pricing update [5:12].\n"
        f"* [ ] <@{REAL_B}> send the proposal email today with <@{REAL_A}> CC'd [48:43].\n"
        f"* [ ] <@{REAL_A}> and <@{REAL_B}> review the board tomorrow [1:06:24].\n\n"
        "---\n\n"
        "*This tool uses AI to generate notes, so some information may be inaccurate. They're based on the "
        "huddle transcript and thread and can be edited anytime.*\n\n"
        "![F01EXAMPLE2](https://example-ws.slack.com/files/USLACKBOT/F01EXAMPLE2/huddle_transcript)"),
    "section_id_mapping": {
        "temp:C:GXV4e75dc26942d2d7eaafdfd42e": "# :headphones: Huddle AI notes & transcript: 11/30/26",
        "temp:C:GXV0a1b2c3d4e5f60718293a4b5c6d": "## :handshake: Attendees",
        "temp:C:GXV1b2c3d4e5f60718293a4b5c6d7e": "## :star: Summary",
        "temp:C:GXV2c3d4e5f60718293a4b5c6d7e8f": "## :white_check_mark: Action items"},
}


def test_real_shaped_notes_canvas_parse_items_and_select():
    sources = [{"label": "Pair DM", "channelId": REAL_DM, "participantSlackUserIds": [REAL_A, REAL_B]}]
    parsed = run("parse", canvas=REAL_CANVAS, sources=sources)
    assert (parsed["permalink"], parsed["matchedBy"], parsed["transcriptFileId"]) == (REAL_LINK, "both", "F01EXAMPLE2")
    out = run("items", canvas=REAL_CANVAS, sources=sources, workspace="example-ws",
              expectedChannelId=REAL_DM, labels={REAL_A: "Alex", REAL_B: "Jo"})
    assert out["recognized"] is True and out["permalink"] == REAL_LINK
    assert [i["text"] for i in out["items"]] == [
        "Alex verify and push the pricing update",
        "Jo send the proposal email today with Alex CC'd",
        "Alex and Jo review the board tomorrow"]
    assert all(i["url"] == REAL_LINK for i in out["items"])
    assert out["items"][1]["id"] == "huddle:F01EXAMPLE1:" + __import__("hashlib").sha256(
        f"<@{REAL_B}> send the proposal email today with <@{REAL_A}> cc'd".encode()).hexdigest()[:32]
    for name in ("Huddle AI notes & transcript: 11/30/26 with <@U01AAAAAAAA> and <@U01BBBBBBBB>",
                 "Huddle AI notes &amp; transcript: 11/30/26 with &lt;@U01AAAAAAAA&gt; and &lt;@U01BBBBBBBB&gt;"):
        picked = run("select", sources=sources, now=NOW,
                     results=[{"fileId": "F01EXAMPLE1", "title": name, "date": "2026-11-30T15:00:00Z",
                               "channelId": REAL_DM}])
        assert [c["fileId"] for c in picked["candidates"]] == ["F01EXAMPLE1"]
    escaped = dict(REAL_CANVAS, markdown_content=REAL_CANVAS["markdown_content"].replace(" & ", " &amp; ", 1))
    assert run("parse", canvas=escaped, sources=sources)["participants"] == [REAL_A, REAL_B]


def test_items_rejects_unverified_canvas_and_bad_labels():
    assert items(notes().replace("Huddle AI notes", "Meeting notes")).returncode == 2
    assert items(notes(), labels={"alex": "Alex"}).returncode == 2
    assert items(notes(), workspace="bad host!").returncode == 2
    labelled = [{"label": "Pair DM", "channelId": DM, "participantLabels": {A: "Alex"}}]
    assert call("items", {"canvas": {"canvas_id": "F01EXAMPLE1", "markdown_content": notes()},
                          "sources": labelled}).returncode == 0
    bad = [{"label": "Pair DM", "channelId": DM, "participantLabels": {A: ""}}]
    assert call("parse", {"canvas": {"canvas_id": "F01EXAMPLE1", "markdown_content": notes()},
                          "sources": bad}).returncode == 2


def test_channel_only_source_list_works_like_a_dm_source():
    channel = "C0EXAMPLE01"
    members = [A, B, C]
    sources = [{"label": "Private channel", "channelId": channel, "participantSlackUserIds": members,
                "participantLabels": {A: "Alex"}},
               {"label": "Second channel", "channelId": "G0EXAMPLE02"}]
    out = select(sources, [result("F1", title(A, B, C), channel=channel),
                           result("F2", title(A, B), channel=channel),
                           result("F3", title(A), channel="G0EXAMPLE02"),
                           result("F4", title(A, B, C), channel=DM)])
    assert ids(out) == ["F1", "F3"] and out["rejected"] == 2
    assert [c["matchedBy"] for c in out["candidates"]] == ["both", "channel"]

    link = f"https://example.slack.com/archives/{channel}/p1796049319503549"
    body = notes(f"* [ ] <@{A}> send the channel recap [2:00].").replace(PERMALINK, link)
    body = body.replace(f"with <@{A}> and <@{B}>", f"with <@{A}>, <@{B}> and <@{C}>")
    parsed = call("parse", {"canvas": {"canvas_id": "F01EXAMPLE1", "markdown_content": body},
                            "sources": sources, "expectedChannelId": channel})
    assert parsed.returncode == 0, parsed.stderr
    verified = json.loads(parsed.stdout)
    assert verified["channelId"] == channel and verified["label"] == "Private channel"
    assert verified["matchedBy"] == "both" and verified["participants"] == sorted(members)

    got = call("items", {"canvas": {"canvas_id": "F01EXAMPLE1", "markdown_content": body},
                         "sources": sources, "labels": {A: "Alex"}, "workspace": "example"})
    assert got.returncode == 0, got.stderr
    assert json.loads(got.stdout)["items"] == [
        {"id": digest(f"<@{A}> send the channel recap"), "text": "Alex send the channel recap", "url": link}]
