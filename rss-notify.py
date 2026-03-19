"""
RSS Notifier script - Search reddit for specific keywords in specific
subreddits, then trigger some logic for matches.
"""

import json
from typing import cast
from datetime import datetime, timezone
import time
from pathlib import Path

import feedparser

# --- Configuration ---

SUBREDDITS: list[str] = [
    "python",
    "linux",
]

#! THESE MUST BE LOWERCASE
KEYWORDS: list[str] = [
    "ai",
    "slop",
    "vibe",
]

# Where to store seen post IDs across runs
STORAGE_DIR: Path = Path.home() / "rss_notifier"
STATE_FILE: Path = STORAGE_DIR / "seen.json"

# Amount of days to keep seen entries
DELETE_AFTER = 7

CUTOFF = DELETE_AFTER * 3600 * 24

# ensure the STORAGE DIR exists
try:
    STORAGE_DIR.mkdir(exist_ok=True)
except Exception as e:
    print("\nERROR: Could not create dir for program. See below.\n")
    print("Traceback:\n=========================================\n")
    raise e
    

def load_seen() -> dict[str, float]:
    if STATE_FILE.exists():
        data: dict[str, float] = json.loads(STATE_FILE.read_text())
        assert isinstance(data, dict) # crash loud if this is wrong
        return data
    else:
        # if the file does not exist yet, return an empty dict
        return dict()


def save_seen(seen: dict[str, float]) -> None:

    cutoff = time.time() - CUTOFF

    # timestamps below the cutoff will be skipped.
    # key = entry_id, value = timestamp
    cleaned_seen = {k: v for k, v in seen.items() if v > cutoff}

    STATE_FILE.write_text(json.dumps(cleaned_seen))


def send_notification(title: str, keywords: list[str]) -> None:
    "Whatever you want to happen when there's matches found"

    # add logic here when ready


# --- Core logic ---

def check_feeds() -> None:

    seen: dict[str, float] = load_seen()
    newly_seen: dict[str, float] = {}

    for sub in SUBREDDITS:
        feed = feedparser.parse(f"https://www.reddit.com/r/{sub}/.rss")
        feed = cast(feedparser.util.FeedParserDict, feed)

        for entry in feed.entries:
            entry = cast(feedparser.util.FeedParserDict, entry)

            # Attributes on the entry dict such as 'id' and 'title' are set
            # by Reddit's API and should always be present. If it doesn't work
            # then the program should fail loudly, which is why simple
            # dictionary lookups are sufficient here.

            if entry["id"] in seen:
                continue

            dt = datetime(
                entry.published_parsed.tm_year,
                entry.published_parsed.tm_mon,
                entry.published_parsed.tm_mday,
                entry.published_parsed.tm_hour,
                entry.published_parsed.tm_min,
                entry.published_parsed.tm_sec,
                tzinfo=timezone.utc)

            newly_seen[entry["id"]] = dt.timestamp()

            matched_keywords = [kw for kw in KEYWORDS if kw in entry["title"]]

            if matched_keywords:
                send_notification(entry["title"], matched_keywords)

    total_seen = seen | newly_seen
    save_seen(total_seen)



if __name__ == "__main__":
    check_feeds()