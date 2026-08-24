"""Read-only Reddit discovery via the official API (PRAW). Never posts."""

import os
import time

import praw


def _submission_record(submission, subreddit, matched_query):
    return {
        "id": submission.id,
        "source": f"reddit:{subreddit}",
        "subreddit": subreddit,
        "title": submission.title,
        "selftext": submission.selftext or "",
        "url": f"https://www.reddit.com{submission.permalink}",
        "author": str(submission.author) if submission.author else "[deleted]",
        "created_utc": submission.created_utc,
        "score": submission.score,
        "num_comments": submission.num_comments,
        "flair": submission.link_flair_text or "",
        "matched_queries": [matched_query],
    }


def collect(config):
    reddit = praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent=os.environ.get(
            "REDDIT_USER_AGENT", "bikequiver-lead-discovery/0.1 (read-only)"
        ),
    )
    reddit.read_only = True

    search_cfg = config["search"]
    intent_phrases = config["intent_phrases"]
    candidates = {}

    for subreddit_name in config["subreddits"]:
        sub = reddit.subreddit(subreddit_name)

        for phrase in intent_phrases:
            try:
                results = sub.search(
                    f'"{phrase}"',
                    sort="new",
                    time_filter=search_cfg["time_filter"],
                    limit=search_cfg["posts_per_query"],
                )
                for s in results:
                    if s.id in candidates:
                        candidates[s.id]["matched_queries"].append(f"search:{phrase}")
                    else:
                        candidates[s.id] = _submission_record(
                            s, subreddit_name, f"search:{phrase}"
                        )
            except Exception as e:
                print(f"  ! search failed r/{subreddit_name} '{phrase}': {e}")
            time.sleep(0.5)

        try:
            for s in sub.new(limit=search_cfg["new_sweep_limit"]):
                text = f"{s.title} {s.selftext or ''}".lower()
                hit = next((p for p in intent_phrases if p.lower() in text), None)
                if hit is None:
                    continue
                if s.id in candidates:
                    candidates[s.id]["matched_queries"].append(f"new-sweep:{hit}")
                else:
                    candidates[s.id] = _submission_record(
                        s, subreddit_name, f"new-sweep:{hit}"
                    )
        except Exception as e:
            print(f"  ! /new sweep failed r/{subreddit_name}: {e}")

        print(f"  r/{subreddit_name}: {sum(1 for c in candidates.values() if c['subreddit'] == subreddit_name)} candidates")

    return list(candidates.values())
