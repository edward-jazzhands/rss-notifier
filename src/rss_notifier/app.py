"""
RSS Notifier script - Search reddit for specific keywords in specific
subreddits, then trigger some logic for matches.
"""

# Standard library
import json
from typing import cast, Any
from datetime import datetime, timezone
import time
import random
from pathlib import Path

# Third party
import feedparser
import click
from fake_useragent import UserAgent

# TODO
# [ ] Make script read subreddits and keywords from config.json


# --- Configuration ---

DEFAULT_CONFIG = {
    "SUBREDDITS": ["python", "linux"],
    "KEYWORDS": ["ai", "slop", "vibe"]
}

# Where to store seen post IDs across runs
STORAGE_DIR: Path = Path.home() / "rss_notifier"
CONFIG_FILE: Path = STORAGE_DIR / "config.json"
STATE_FILE: Path = STORAGE_DIR / "seen.json"
USERAGENT_FILE: Path = STORAGE_DIR / "useragent.txt"

# Amount of days to keep seen entries
DELETE_AFTER = 7

CUTOFF = DELETE_AFTER * 3600 * 24


def load_seen() -> dict[str, float]:

    # if STATE_FILE.exists():
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return data
    else:
        # if the file does not exist yet, return an empty dict
        print("No existing seen file found.")
        return dict()

def save_seen(seen: dict[str, float]) -> None:

    cutoff = time.time() - CUTOFF

    # timestamps below the cutoff will be skipped.
    # key = entry_id, value = timestamp
    cleaned_seen = {k: v for k, v in seen.items() if v > cutoff}

    STATE_FILE.write_text(json.dumps(cleaned_seen))


def load_useragent(new_header: bool) -> str:

    if not new_header and USERAGENT_FILE.exists():
        print("Using existing 'useragent.txt' file.")
        with open(USERAGENT_FILE, "r") as f:
            user_agent = f.read()
    else:
        print("Getting new user-agent header")
        ua = UserAgent()
        user_agent = ua.random
        with open(USERAGENT_FILE, "w") as f:
            f.write(user_agent)

    return user_agent

def load_config():

    if CONFIG_FILE.exists():
        print("Using existing 'config.json' file.")
        config_dict = json.loads(CONFIG_FILE.read_text())
    else:
        print("Generating new config.json file")
        with open(CONFIG_FILE, "w") as f:
            f.write(json.dumps(DEFAULT_CONFIG, indent=4))

def send_notification(title: str, keywords: list[str]) -> None:
    "Whatever you want to happen when there's matches found"

    # add logic here when ready
    print(f"Found a new match: {title} | Matched keywords: {keywords}")



def run_logic(delay: bool, delay_time: int, new_header: bool) -> None:

    try:
        STORAGE_DIR.mkdir(exist_ok=True)
    except Exception as e:
        print("\nERROR: Could not create dir for program. See below.\n")
        print("Traceback:\n=========================================\n")
        raise e
        
    user_agent = load_useragent(new_header)
    seen: dict[str, float] = load_seen()
    newly_seen: dict[str, float] = {}

    # The delay is here because if any of the config stuff above doesn't work
    # or crashes then we want the user to be alerted immediately

    if delay:
        if delay_time < 0:
            # negative time means random choice
            delay_time = random.randint(5, 300)
        print(f"Delaying for {delay_time} seconds...")
        time.sleep(delay_time)

    for sub in SUBREDDITS:
        print(f"Checking subreddit '{sub}' ")
        input("Input to continue")
        feed = feedparser.parse(
            f"https://www.reddit.com/r/{sub}/.rss",
            agent=user_agent
        )
        feed = cast(feedparser.util.FeedParserDict, feed)

        print(f"{sub} returned {len(feed)} entries.")

        if feed.get("bozo"):
            print(f"ERROR: Failed to parse feed for r/{sub}")
            return

        for entry in feed.entries:
            entry = cast(feedparser.util.FeedParserDict, entry)

            # Attributes on the entry dict such as 'id' and 'title' are set
            # by Reddit's API and should always be present. If it doesn't work
            # then the program should fail loudly, which is why simple
            # dictionary lookups are sufficient here.

            if entry["id"] in seen:
                print(f"Title: {entry['title']} | seen this entry already...")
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
            else:
                print(f"No matched keywords in: {entry['title']}")

    total_seen = seen | newly_seen
    save_seen(total_seen)



@click.command(no_args_is_help=True)
@click.option(
    "--no-delay",
    is_flag = True,
    default = False,
    show_default = True,
    help = "Disable the randomized start delay",
)
@click.option(
    "--set-delay",
    default = -1,
    show_default = True,
    help = "Manually enter a start delay in seconds. "
    "Default (-1) means random choice between 5-300 seconds",
)
@click.option(
    "--new-header",
    is_flag = True,
    default = False,
    show_default = True,
    help = "Force the program to pick a new header. Use if existing header has problems."
)
def cli(no_delay: bool, set_delay: int, new_header: bool):
    """RSS-based keyword watcher for Reddit"""
    
    run_logic(
        delay=no_delay,
        delay_time=set_delay, 
        new_header=new_header
    )

def main_entry():

    try:
        cli()
    except click.Abort:
        print("\n")
    # anything else will raise