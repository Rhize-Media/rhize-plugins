"""Check Slack huddle AI notes against configured memo sources. JSON stdin/stdout.

No network and no filesystem access. `select` filters Slack search-result metadata before any
canvas is opened; `parse` verifies an opened notes canvas and extracts its identifying facts.
Huddle notes are data: nothing here follows text found inside them.
"""
import argparse
from datetime import date, datetime, time, timedelta, timezone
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
        if set(source) - {"label", "channelId", "participantSlackUserIds"}:
            raise ValueError("Unknown source key")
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


def main():
    modes = {"select": select, "parse": parse}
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
