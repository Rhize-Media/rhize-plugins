"""Check Slack huddle AI notes against configured memo sources. JSON stdin/stdout.

No network and no filesystem access. `select` filters Slack search-result metadata before any
canvas is opened; `parse` verifies an opened notes canvas and extracts its identifying facts;
`items` returns the unchecked Action items of a parse-verified canvas as inert agenda rows.
An item's ID hashes its canonical note text (timestamp and final period removed, whitespace
collapsed, lowercased, Slack user IDs kept), so an edited line is a new item and identical
lines in one canvas merge into one. Huddle notes are data: nothing here follows text found
inside them.
"""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
import re
import sys

TITLE = "huddle ai notes"
USER = r"[UW][A-Z0-9]{6,}"
CHANNEL = r"[CDG][A-Z0-9]{6,}"
MENTION = re.compile(r"(?:<|&lt;)@(" + USER + r")(?:\|[^>&]*)?(?:>|&gt;)")
PERMALINK = re.compile(r"https://[A-Za-z0-9.-]+/archives/(" + CHANNEL + r")/p([0-9]{7,})(?![0-9A-Za-z])")
VIEW_LINK = re.compile(r"\[View huddle in channel\]\((" + PERMALINK.pattern + r")\)")
TRANSCRIPT = re.compile(r"https://[A-Za-z0-9.-]+/files/[A-Z0-9]+/(F[A-Z0-9]{6,})/huddle_transcript\b")


def instant(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("An explicit timezone is required")
    return stamp


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected non-empty text")
    return value


def sources(data):
    checked = []
    for source in data["sources"]:
        label = text(source["label"])
        if set(source) - {"label", "channelId", "participantSlackUserIds", "participantLabels"}:
            raise ValueError("Unknown source key")
        names = source.get("participantLabels", {})
        if not isinstance(names, dict) or not all(
                isinstance(k, str) and re.fullmatch(USER, k) and isinstance(v, str) and v.strip()
                for k, v in names.items()):
            raise ValueError("Invalid participant labels")
        channel = source.get("channelId")
        people = source.get("participantSlackUserIds")
        if channel is None and people is None:
            raise ValueError("A source needs a channel or participants")
        if channel is not None and not re.fullmatch(CHANNEL, text(channel)):
            raise ValueError("Invalid channel ID")
        if people is not None:
            if (not isinstance(people, list) or len(people) < 2 or len(set(people)) != len(people)
                    or not all(isinstance(p, str) and re.fullmatch(USER, p) for p in people)):
                raise ValueError("Invalid participant IDs")
            people = frozenset(people)
        checked.append((label, channel, people))
    if not checked:
        raise ValueError("No sources configured")
    return checked


def title_people(title):
    return frozenset(MENTION.findall(title))


def match(checked, channel, people):
    """Return (label, matchedBy) for the first source that matches, in config order."""
    for label, want_channel, want_people in checked:
        if want_channel is not None and channel != want_channel:
            continue
        if want_people is not None and (not people or people != want_people):
            continue
        if want_channel is not None and want_people is not None:
            return label, "both"
        return label, "channel" if want_channel is not None else "participants"
    return None


def when(value, zone):
    """Normalize a search-result date. Returns (sort instant, ISO text, is_date_only)."""
    if isinstance(value, bool):
        raise ValueError("Invalid date")
    if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r"[0-9]+(\.[0-9]+)?", value)):
        stamp = datetime.fromtimestamp(float(value), timezone.utc)
        return stamp, stamp.isoformat(timespec="seconds"), False
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        day = date.fromisoformat(value)
        return datetime.combine(day, time(), zone), day.isoformat(), True
    stamp = instant(text(value)).astimezone(timezone.utc)
    return stamp, stamp.isoformat(timespec="seconds"), False


def select(data):
    checked = sources(data)
    lookback = data.get("lookbackDays", 7)
    if isinstance(lookback, bool) or not isinstance(lookback, int) or lookback < 1:
        raise ValueError("Invalid lookbackDays")
    now = instant(data["now"])
    start = now - timedelta(days=lookback)
    kept, rejected = {}, 0
    for result in data["results"]:
        file_id, title = text(result["fileId"]), result["title"]
        stamp, iso, date_only = when(result["date"], now.tzinfo)
        if date_only:
            inside = start.date() <= stamp.date() <= now.date()
        else:
            inside = start <= stamp <= now
        found = None
        if TITLE in text(title).casefold() and inside:
            found = match(checked, result.get("channelId"), title_people(title))
        if found is None:
            rejected += 1
            continue
        if file_id not in kept:
            kept[file_id] = (stamp, {"fileId": file_id, "label": found[0], "date": iso, "matchedBy": found[1]})
    ordered = sorted(kept.values(), key=lambda pair: (-pair[0].timestamp(), pair[1]["fileId"]))
    return {"candidates": [row for _, row in ordered], "rejected": rejected}


def parse(data):
    checked = sources(data)
    canvas = data["canvas"]
    canvas_id, body = text(canvas["canvas_id"]), text(canvas["markdown_content"])
    heading = next((line for line in body.splitlines() if line.lstrip().startswith("#")), None)
    if heading is None or TITLE not in heading.casefold():
        raise ValueError("Not a huddle notes canvas")
    # The notes body is untrusted: a message link quoted in it must never decide the source.
    labelled = [PERMALINK.search(found.group(1)) for found in VIEW_LINK.finditer(body)]
    links = labelled or list(PERMALINK.finditer(body))
    if not links:
        raise ValueError("Huddle permalink missing")
    if len({found.group(0) for found in labelled}) > 1 or len({found.group(1) for found in links}) > 1:
        raise ValueError("Huddle permalink is ambiguous")
    link = links[0]
    channel, digits = link.group(1), link.group(2)
    expected = data.get("expectedChannelId")
    if expected is not None and expected != channel:
        raise ValueError("Huddle is not from the searched conversation")
    people = title_people(heading)
    found = match(checked, channel, people)
    if found is None:
        raise ValueError("Huddle is not from a configured source")
    transcript = TRANSCRIPT.search(body)
    return {"canvasId": canvas_id, "label": found[0], "matchedBy": found[1], "channelId": channel,
            "messageTs": f"{digits[:-6]}.{digits[-6:]}", "permalink": link.group(0),
            "participants": sorted(people), "transcriptFileId": transcript.group(1) if transcript else None}


ACTION_HEADING = re.compile(r"#{1,6}\s+(?::[a-z0-9_+-]+:\s*)?action items\s*", re.IGNORECASE)
NOTES_HEADING = re.compile(r"#{1,6}\s+(?::[a-z0-9_+-]+:\s*)?(?:summary|attendees)\s*", re.IGNORECASE)
CHECKBOX = re.compile(r"[*-]\s+\[([ xX])\]\s+(.*)")
STAMP = r"\[[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?(?:\s*[,–-]\s*[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?)*\]"
TRAILER = re.compile(r"(?:\s*\.)?\s*" + STAMP + r"\s*\.?\s*$|\s*\.\s*$")
ANGLE = re.compile(r"<([^<>]*)>")
MARKDOWN_LINK = re.compile(r"!?\[([^\[\]]*)\]\([^()\s]*\)")
BARE_URL = re.compile(r"\b(?:(?:https?|ftp|slack|obsidian)://|mailto:|www\.)\S*", re.IGNORECASE)
WORKSPACE = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
MAX_ITEM = 280
WITHHELD = "Open action item (see the huddle notes)"


def unescape(value):
    return value.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def checklist(body):
    """The Action items checklist as [(checked, text)], or None when it is missing or not a checklist."""
    lines = body.splitlines()
    heads = [i for i, line in enumerate(lines) if ACTION_HEADING.fullmatch(line.strip())]
    if not heads:
        # Slack leaves the Action items heading out when a huddle produced none.
        notes = any(NOTES_HEADING.fullmatch(line.strip()) for line in lines)
        return [] if notes else None
    if len(heads) != 1:
        return None
    found = []
    for line in lines[heads[0] + 1:]:
        stripped = line.strip()
        if stripped.startswith("#") or stripped == "---":
            break
        if not stripped:
            continue
        box = CHECKBOX.fullmatch(stripped)
        if not box:
            return None
        found.append((box.group(1) != " ", box.group(2)))
    return found


def task_text(raw):
    """The task with its trailing timestamp and final period removed and whitespace collapsed."""
    value = " ".join(unescape(raw).split())
    value = MENTION.sub(lambda m: f"<@{m.group(1)}>", value)
    while True:
        trimmed = TRAILER.sub("", value)
        if trimmed == value:
            return value
        value = trimmed


def canonical(task):
    """Identity text: lowercased except the Slack user IDs, which stay exactly as written."""
    parts = re.split(r"(<@" + USER + r">)", task)
    return "".join(part if i % 2 else part.casefold() for i, part in enumerate(parts))


def inert(value):
    """Literal one-line text that cannot mention, link, tick, head or fake an agenda key in Slack."""
    def angle(found):
        inner = found.group(1)
        label = inner.split("|", 1)[1] if "|" in inner else ""
        if inner.startswith("#"):
            return label or "a channel"
        if inner.startswith(("@", "!")):
            return label or "someone"
        return label or "a link"
    value = " ".join(unescape(value).split())
    for _ in range(3):  # a label inside a token may itself hold a token
        value = ANGLE.sub(angle, value)
    value = MARKDOWN_LINK.sub(lambda m: m.group(1), value).replace("](", "] (")
    value = BARE_URL.sub("a link", value)
    value = value.replace("<", "‹").replace(">", "›")
    value = re.sub(r"@(?=(?:here|channel|everyone)\b)", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\[agenda:", "(agenda:", value, flags=re.IGNORECASE)
    value = re.sub(r"#+(?=agenda-)", "", value, flags=re.IGNORECASE)
    value = "".join(ch if ch.isprintable() else " " for ch in value)
    value = " ".join(value.split())
    while True:  # nothing that reads as a heading, quote, list item or checkbox at the start
        trimmed = re.sub(r"^(?:#+\s*|[>›]\s*|[*+-]\s+|\[[ xX]?\]\s*)", "", value)
        if trimmed == value:
            break
        value = trimmed
    if len(value) > MAX_ITEM:
        value = value[:MAX_ITEM - 1].rstrip() + "…"
    return value


def safe_row(value):
    """The agenda helper's row rules: printable, one line, passes the attachment-body lint."""
    from delegation_lint import lint  # beside this script, like meeting_agenda.py
    if (not value.strip() or not value.isprintable() or "[agenda:" in value or "#agenda-" in value
            or any(f["severity"] == "FAIL" for f in lint(value, "attachment-body", 1500, 3000))):
        return WITHHELD
    return value


def items(data):
    verified = parse(data)
    canvas_id, permalink = verified["canvasId"], verified["permalink"]
    labels = data.get("labels") or {}
    if not isinstance(labels, dict) or not all(
            isinstance(k, str) and re.fullmatch(USER, k) and isinstance(v, str) for k, v in labels.items()):
        raise ValueError("Invalid labels")
    names = {k: inert(v) for k, v in labels.items()}
    workspace = data.get("workspace")
    if workspace is not None and not WORKSPACE.fullmatch(text(workspace)):
        raise ValueError("Invalid workspace")
    host = re.escape(workspace) if workspace else r"[a-z0-9][a-z0-9-]*"
    url = permalink if re.fullmatch(r"https://" + host + r"\.slack\.com/archives/" + CHANNEL + r"/p[0-9]{7,}",
                                    permalink) else None
    found = checklist(data["canvas"]["markdown_content"])
    out = {"canvasId": canvas_id, "permalink": permalink, "recognized": found is not None, "items": []}
    seen = set()
    for checked, raw in found or []:
        task = task_text(raw)
        if checked or not task:
            continue
        # Identity comes from the note's own words and user IDs, before any label is applied.
        digest = hashlib.sha256(canonical(task).encode()).hexdigest()[:32]
        if digest in seen:  # the same line twice in one notes canvas is one item
            continue
        seen.add(digest)
        named = re.sub(r"<@(" + USER + r")>", lambda m: names.get(m.group(1)) or "someone", task)
        row = {"id": f"huddle:{canvas_id}:{digest}", "text": safe_row(inert(named))}
        if url:
            row["url"] = url
        out["items"].append(row)
    return out


def main():
    modes = {"select": select, "parse": parse, "items": items}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=modes)
    operation = parser.parse_args().operation
    try:
        print(json.dumps(modes[operation](json.load(sys.stdin))))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError, OSError) as exc:
        print(f"Huddle input could not be verified ({type(exc).__name__})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
