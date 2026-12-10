"""Prepare shared-agenda updates from verified provider reads. JSON stdin/stdout, no network.

canvas-lock is the only operation that touches the local filesystem: it creates or removes
one lock file per canvas under RHIZE_AGENDA_LOCK_DIR (default ~/.claude/rhize-ops/locks).
huddle-audience checks a huddle agenda's Slack conversation from facts the caller read; it prints
the decision and exits 0 when the audience is allowed and 3 when it is refused.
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


SLACK_USER = re.compile(r"[UW][A-Z0-9]{6,}")
SLACK_CONVERSATION = re.compile(r"[CDG][A-Z0-9]{6,}")


def slack_users(values, minimum):
    if (not isinstance(values, list) or len(values) < minimum or len(set(values)) != len(values)
            or not all(isinstance(v, str) and SLACK_USER.fullmatch(v) for v in values)):
        raise ValueError("Invalid Slack user IDs")
    return set(values)


PUBLIC_CHANNEL_WARNING = ("public channel allowed by meetingAgenda.allowPublicChannel: any full workspace "
                          "member can read the agenda canvas and memo pre-reads")


def huddle_audience(data):
    """Decide whether a huddle agenda's Slack conversation has an allowed audience.

    Allowed: the DM between the two editors, or a private channel whose members are all named
    (the two editors plus `channelMembers`) and include both editors. With `allowPublicChannel`
    true, a public channel that both editors belong to is also allowed, with a warning; its other
    members are not checked. Decided from the conversation facts alone; the ID's prefix is never
    used to tell a DM from a channel.
    """
    channel = data["channel"]
    channel_id = channel["id"]
    if not isinstance(channel_id, str) or not SLACK_CONVERSATION.fullmatch(channel_id):
        raise ValueError("Invalid conversation ID")
    editors = slack_users(data["editors"], 2)
    if len(editors) != 2:
        raise ValueError("Expected two distinct editors")
    extra = data.get("channelMembers")
    named = editors | (slack_users(extra, 1) if extra is not None else set())
    members = slack_users(channel["members"], 0)
    allow_public = data.get("allowPublicChannel", False)
    if not isinstance(allow_public, bool):
        raise ValueError("Invalid allowPublicChannel")
    flags = {}
    for flag in ("is_im", "is_mpim", "is_private"):
        value = channel.get(flag, False if flag != "is_private" else None)
        if value is not None and not isinstance(value, bool):
            raise ValueError(f"Invalid {flag}")
        flags[flag] = value

    def refuse(reason, detail, **more):
        raise Held({"allowed": False, "channelId": channel_id, "reason": reason, "detail": detail, **more})

    if data.get("slackChannelId") != channel_id:
        refuse("channel-mismatch", "The conversation read is not the configured slackChannelId.")
    if channel.get("membersComplete") is not True:
        refuse("membership-incomplete", "The member list was not read to the end, so the audience is unknown.")
    if flags["is_im"]:
        if members != editors:
            refuse("dm-not-the-editors", "A DM agenda must be the DM between the two editors.")
        return {"allowed": True, "channelId": channel_id, "kind": "dm", "members": sorted(members)}
    if flags["is_mpim"]:
        refuse("group-dm", "A group DM is not a supported venue; use a private channel instead.")
    if flags["is_private"] is None:
        refuse("privacy-unknown", "The read did not say whether the channel is private.")
    if not flags["is_private"]:
        if not allow_public:
            refuse("public-channel", "A public channel is open to the whole workspace; use a private channel.")
        if not editors <= members:
            refuse("editor-not-member", "Both editors must be members of the channel.",
                   missingEditors=sorted(editors - members))
        return {"allowed": True, "channelId": channel_id, "kind": "public-channel", "members": sorted(members),
                "warning": PUBLIC_CHANNEL_WARNING}
    if not editors <= members:
        refuse("editor-not-member", "Both editors must be members of the channel.",
               missingEditors=sorted(editors - members))
    if not members <= named:
        refuse("unnamed-members", "Every channel member must be one of the editors or listed in channelMembers.",
               unnamedMembers=sorted(members - named))
    return {"allowed": True, "channelId": channel_id, "kind": "private-channel", "members": sorted(members)}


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
        bug = " \U0001F527" if kind_name == "bug" else ""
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


CANVAS_SPECIAL = re.compile(r"([\\\[\]*_`~])")


def canvas_literal(value):
    """Checked external text, escaped so a Slack canvas shows it literally and it cannot format.

    Slack honours a backslash before each of these characters and stores the bare character, so a
    read-back returns the original text. Row identity is the marker key alone, so a row written
    before this escaping, or a reworded one, still matches. Only text is escaped: heading markup,
    the row's leading dash and the marker link are written by this helper and stay as they are.
    """
    return CANVAS_SPECIAL.sub(r"\\\1", canvas_text(value))


SECTION_ORDER = ("discussion", "jira")
HEADING = re.compile(r"(#{1,6}) ")


def heading_level(text):
    found = HEADING.match(text.lstrip())
    return len(found.group(1)) if found else None


def block_order(text, mapping):
    """The read's blocks as (id, text) in their order in `text`, and the ids whose place is a guess.

    A saved read's JSON key order is not guaranteed, so order comes from position in the markdown. If
    the mapping order already fits (each block found searching forward from the previous block's end),
    it is kept unchanged. Otherwise, from the cursor, the block found earliest is next (longer text
    first on a tie, then mapping order) and the cursor moves past it, so repeated identical texts take
    successive positions. A block that cannot be found, or an empty block that would have to move, is
    refused. After a reorder, the ids of blocks whose text another block shares are returned as
    guesses: those texts' positions are known, but not which id holds which.
    """
    blocks = [(sid, value or "") for sid, value in mapping.items()]
    cursor = 0
    for _, value in blocks:
        at = text.find(value, cursor)
        if at < 0:
            break
        cursor = at + len(value)
    else:
        return blocks, set()
    remaining, ordered, cursor = list(enumerate(blocks)), [], 0
    while remaining:
        best = None
        for index, (sid, value) in remaining:
            if not value.strip():
                raise ValueError("Agenda block order unclear")
            at = text.find(value, cursor)
            if at < 0:
                raise ValueError("Agenda block order unclear")
            rank = (at, -len(value), index)
            if best is None or rank < best[0]:
                best = (rank, index, sid, value)
        (at, _, _), index, sid, value = best
        ordered.append((sid, value))
        remaining = [entry for entry in remaining if entry[0] != index]
        cursor = at + len(value)
    counts = {}
    for _, value in ordered:
        counts[value] = counts.get(value, 0) + 1
    return ordered, {sid for sid, value in ordered if counts[value] > 1}


def section_range(mapping, key, markdown):
    """The blocks of the section whose heading carries `key`, in the canvas's block order.

    Returns None when no heading line carries the key. More than one such heading is refused. Blocks
    are ordered by their position in `markdown` (`block_order`); an order that cannot be
    established, or a section end whose block id is a guess, is refused. The range runs from the
    heading to the block before the next heading of the same or higher level, or to the end of the
    canvas; `anchor` is its last block (the heading itself when nothing is under it), and `text` is
    everything inside it, so a key in any of several adjacent list blocks is found.
    """
    pattern = tag_pattern(key)
    found = [sid for sid, value in mapping.items()
             for line_text in (value or "").splitlines()
             if heading_level(line_text) and pattern.search(line_text)]
    if not found:
        return None
    if len(found) > 1:
        raise ValueError("Ambiguous agenda heading")
    blocks, guessed = block_order(markdown, mapping)
    start = next(index for index, (sid, _) in enumerate(blocks) if sid == found[0])
    number, level = next((n, heading_level(t)) for n, t in enumerate(blocks[start][1].splitlines())
                         if heading_level(t) and pattern.search(t))

    def closes(text):
        other = heading_level(text)
        return other is not None and other <= level

    head = blocks[start][1].splitlines()
    if any(closes(text) for text in head[number + 1:]):
        raise ValueError("Agenda section boundary unclear")
    inside, end = ["\n".join(head[number:])], start
    for index in range(start + 1, len(blocks)):
        lines = [text for text in blocks[index][1].splitlines() if text.strip()]
        if lines and closes(lines[0]):
            break
        # A block that holds a closing heading after other text cannot be split by an append.
        if any(closes(text) for text in lines):
            raise ValueError("Agenda section boundary unclear")
        inside.append(blocks[index][1])
        end = index
    if blocks[end][0] in guessed:
        raise ValueError("Agenda block order unclear")
    return {"heading": blocks[start][0], "anchor": blocks[end][0], "text": "\n".join(inside)}


def canvas_sections(data):
    """The requested sections in canonical order: `sections`, or the single legacy `group`."""
    if "sections" not in data:
        return [{"group": data["group"], "sectionLabel": data["sectionLabel"], "rows": data["rows"]}], False
    sections = data["sections"]
    if not isinstance(sections, list) or not sections:
        raise ValueError("No agenda sections")
    by_group = {}
    for item in sections:
        if set(item) - {"group", "sectionLabel", "rows"}:
            raise ValueError("Unknown section key")
        group = item["group"]
        if group not in SECTION_ORDER or group in by_group:
            raise ValueError("Unknown or repeated agenda section")
        if not isinstance(item["rows"], list):
            raise TypeError("Section rows must be a list")
        by_group[group] = {"group": group, "sectionLabel": item["sectionLabel"], "rows": item["rows"]}
    return [by_group[g] for g in SECTION_ORDER if g in by_group], True


def canvas_update(data):
    text, mapping = canvas_read(data)
    requested, multi = canvas_sections(data)
    if requested[0]["group"] not in SECTION_ORDER:
        raise ValueError("Unknown agenda section")
    # Same derivation as docs_update, so both providers agree on every key.
    meeting_anchor = anchor(data["seriesId"], instant(data["originalStart"]).isoformat())
    meeting = meeting_anchor[len("agenda_"):][:32]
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

    def row_line(key, row):
        value = canvas_literal(row["text"])
        url = row.get("url")
        if url:
            if not re.fullmatch(r"https://[^\s<>()\[\]]+", url) or "#agenda-" in url:
                raise ValueError("Invalid task URL")
            return f"- [{value}]({url}) {marker(home, key)}"
        return f"- {value} {marker(home, key)}"

    planned, misplaced, placements = [], [], {}
    for item in requested:
        section_anchor = anchor(meeting_anchor, item["group"])
        section = section_anchor[len("agenda_"):][:32]
        has_section = present(section)
        bounds = section_range(mapping, section, text)
        if has_section != (bounds is not None):
            raise ValueError("Ambiguous agenda anchor")
        pending, seen = [], set()
        for row in item["rows"]:
            if not row["id"]:
                raise ValueError("Missing row ID")
            if row["id"] in seen:
                raise ValueError("Duplicate row ID")
            seen.add(row["id"])
            key = tag_key(section_anchor, row["id"])
            if not present(key):
                pending.append((key, row))
                placements[key] = section
            elif not (bounds and tag_pattern(key).search(bounds["text"])):
                # Already on the canvas under another heading: never add a second copy or move it.
                misplaced.append({"key": key, "group": item["group"]})
        # A section is written when it has new rows; an empty Jira recap still gets its heading once.
        if pending or (item["group"] == "jira" and not has_section):
            planned.append((item, section, pending, bounds))
    has_meeting = present(meeting)
    result = {"conflicts": [{"key": k, "count": n} for k, n in conflicts.items()],
              "warnings": warnings, "misplaced": misplaced, "placements": placements}
    written = {item["group"]: [k for k, _ in pending] for item, _, pending, _ in planned}
    extra = {"sections": [{"group": item["group"], "keys": written.get(item["group"], [])}
                          for item in requested]} if multi else {}
    if not planned:
        return {"operations": [], "keys": [], **extra, **result, "status": "already present"}
    operations, fresh = [], []
    for item, section, pending, bounds in planned:
        body = "\n".join(row_line(key, row) for key, row in pending)
        if bounds:
            # After the section's last block, so new rows land below older rows and a person's notes.
            operations.append({"edit_type": "append", "section_id": bounds["anchor"], "content": body})
        else:
            heading = f"### {canvas_literal(item['sectionLabel'])} {marker(home, section)}"
            fresh.append(heading + ("\n\n" + body if body else ""))
    if fresh:
        # New sections travel together under the meeting heading, Discussion before Jira.
        content = "\n\n".join(fresh)
        if has_meeting:
            # Directly under the meeting heading, above that meeting's older sections (unchanged).
            operations.append({"edit_type": "append", "section_id": locate(meeting), "content": content})
        else:
            content = f"## {canvas_literal(data['meetingLabel'])} {marker(home, meeting)}\n\n" + content
            meetings = {sid: value for sid, value in mapping.items()
                        if re.match(r"## [^\n]*(\[agenda:|#agenda-[0-9a-f]{32}\))", (value or "").lstrip())}
            newest = next(iter(meetings), None)
            if len(meetings) > 1:
                # The topmost marked meeting by position in the markdown, not by mapping key order.
                ordered, guessed = block_order(text, meetings)
                newest = ordered[0][0]
                if newest in guessed:
                    raise ValueError("Agenda block order unclear")
            if newest:
                operations.append({"edit_type": "prepend", "section_id": newest, "content": content})
            elif mapping:
                # Slack rejects an append without a section, so anchor a first meeting to the last one.
                last = max(mapping, key=lambda sid: text.rfind(mapping[sid]) if mapping[sid] else -1)
                operations.append({"edit_type": "append", "section_id": last, "content": content})
            else:
                operations.append({"edit_type": "append", "content": content})
    keys = [k for _, _, pending, _ in planned for k, _ in pending]
    return {"operations": operations, "keys": keys, **extra, **result}


def canvas_verify(data):
    """Count each key. With the plan's optional `placements`, also check each single key's section.

    Without `placements` the output is exactly {verified, duplicated, missing}. With it, a key found
    once but outside its expected section's range (or whose section cannot be bounded) is listed in
    `misplaced` instead of `verified`. When given, `placements` must name every key in `keys`; a key
    without one is refused (exit 2), as is a malformed `placements`.
    """
    text, mapping = canvas_read(data)
    out = {"verified": [], "duplicated": [], "missing": []}
    placements = data.get("placements")
    if placements is not None:
        if not isinstance(placements, dict):
            raise TypeError("Placements must be an object")
        if any(key not in placements for key in data["keys"]):
            raise ValueError("Placements missing a planned key")
        out["misplaced"] = []
    ranges = {}
    for key in data["keys"]:
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            raise ValueError("Invalid agenda key")
        count = tag_count(text, key)
        if count == 1 and placements is not None:
            section = placements[key]
            if not isinstance(section, str) or not re.fullmatch(r"[0-9a-f]{32}", section):
                raise ValueError("Invalid agenda key")
            if section not in ranges:
                try:
                    ranges[section] = section_range(mapping, section, text)
                except ValueError:
                    ranges[section] = None
            bounds = ranges[section]
            if not (bounds and tag_pattern(key).search(bounds["text"])):
                out["misplaced"].append(key)
                continue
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
             "canvas": canvas_update, "canvas-verify": canvas_verify, "canvas-lock": canvas_lock,
             "huddle-audience": huddle_audience}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=modes)
    operation = parser.parse_args().operation
    # The canvas operations also reject malformed shapes and lock-file errors with exit 2.
    extra = (AttributeError, OSError) if operation.startswith(("canvas", "huddle")) else ()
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
