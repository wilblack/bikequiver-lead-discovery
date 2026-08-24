#!/usr/bin/env python3
"""Forum lead discovery — read-only triage. A human reviews and posts every reply."""

import argparse
import json
from pathlib import Path

import yaml
from dotenv import load_dotenv

import reddit_collector
import render_queue
import triage

HERE = Path(__file__).parent
SEEN_PATH = HERE / "state" / "seen.json"


def load_seen():
    if SEEN_PATH.exists():
        return set(json.loads(SEEN_PATH.read_text()))
    return set()


def save_seen(seen):
    SEEN_PATH.parent.mkdir(exist_ok=True)
    SEEN_PATH.write_text(json.dumps(sorted(seen)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=HERE / "config.yaml", type=Path)
    parser.add_argument("--out", default=HERE / "out", type=Path)
    parser.add_argument("--include-seen", action="store_true",
                        help="include threads already surfaced in a previous run")
    parser.add_argument("--drafts", action="store_true",
                        help="generate suggested-answer drafts with Claude (needs ANTHROPIC_API_KEY)")
    args = parser.parse_args()

    load_dotenv(HERE / ".env")
    config = yaml.safe_load(args.config.read_text())

    print("Collecting from Reddit (read-only)…")
    candidates = reddit_collector.collect(config)
    print(f"{len(candidates)} raw candidates")

    seen = load_seen()
    if not args.include_seen:
        candidates = [c for c in candidates if c["id"] not in seen]
        print(f"{len(candidates)} after seen-filter")

    keep, borderline, dropped = triage.triage(candidates, config)
    print(f"triage: {len(keep)} keep, {len(borderline)} borderline, {len(dropped)} dropped")

    if args.drafts and keep:
        import drafts
        max_drafts = config["filters"].get("max_drafts", 10)
        print(f"Drafting answers for top {min(len(keep), max_drafts)} leads…")
        drafts.generate_drafts(keep, max_drafts)

    md_path, json_path = render_queue.render(keep, borderline, args.out)
    print(f"queue written: {md_path}\n         json: {json_path}")

    seen.update(c["id"] for c in keep + borderline)
    save_seen(seen)


if __name__ == "__main__":
    main()
