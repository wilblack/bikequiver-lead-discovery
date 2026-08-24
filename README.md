# bikequiver-lead-discovery

Read-only triage tool that surfaces high-intent bike fitment/compatibility questions
on Reddit worth a careful human reply. Built by the maintainer of
[bikequiver.com](https://www.bikequiver.com) (a free bike parts compatibility
reference) to find questions to answer personally.

**Hard rule: no auto-replying, ever.** This tool discovers, scores, and drafts —
every reply is reviewed, edited, and posted by a human from a human account.
No posting credentials are stored and no posting code exists: it uses PRAW in
read-only, app-only mode (no user context, no write scopes) and PRAW's built-in
throttling keeps it far under Reddit's free-tier rate limits.

## API access request (required first, since Nov 2025)

Reddit's [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy)
gates new API apps behind a manual request + approval — the "create app" button
just links the policy until you're approved. Submit the Data API access request
form (linked from the policy page / [Data API Wiki](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki)),
category **developer**, with an honest use-case like:

> Personal, single-user, read-only script. I run bikequiver.com, a bike parts
> compatibility reference. The script searches a handful of cycling subreddits
> (r/bikewrench, r/MTB, …) for recent fitment questions so I can read and answer
> them personally, in-thread, from my own account. A few hundred read requests
> about once a week — far under free-tier limits. No posting/voting via the API,
> no data resale or redistribution, no ML/AI training, no ads targeting; only a
> local cache of thread IDs already seen.

Approval is manual and can take days–weeks. Once the approval email arrives,
run the wizard below.

## One-time setup

```sh
./setup_wizard.sh
```

The wizard walks you through creating the Reddit **script** app at
<https://www.reddit.com/prefs/apps>, writes `.env`, optionally captures an
Anthropic key for `--drafts`, sets up the venv, and verifies read-only auth.
Safe to re-run — Enter keeps already-saved values. Never commit `.env`.

<details><summary>Manual setup (if you'd rather not use the wizard)</summary>

1. Log in to Reddit (an established account, not a throwaway).
2. Go to <https://www.reddit.com/prefs/apps> → **create another app…**
   - Type: **script** · Name: `bikequiver-lead-discovery` · Redirect URI: `http://localhost:8080`
3. Copy `.env.example` to `.env` and fill in the **client_id** (under the app name),
   **client_secret**, and your username in the User-Agent.
4. Install deps:

   ```sh
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```

</details>

## Run (manual, ~weekly)

```sh
.venv/bin/python run.py            # discover + triage + queue
.venv/bin/python run.py --drafts   # also draft suggested answers with Claude
```

`--drafts` calls Claude Opus 5 for the top `max_drafts` leads (needs `ANTHROPIC_API_KEY`
in `.env`, or an `ant auth login` profile). Drafts are suggestions only — verify every
claim (the model flags shaky ones with `[VERIFY]`), edit, and post yourself.

Outputs `out/leads-YYYY-MM-DD.md` (ranked queue with per-lead scores, excerpts, and a
status checklist) plus a companion JSON. Threads already surfaced in earlier runs are
skipped via `state/seen.json`; pass `--include-seen` to resurface them.

Tune subreddits, keyword grid, and thresholds in `config.yaml` — no code changes needed.

## Scoring rubric (0–100)

| Axis | Max | What it measures |
|---|---|---|
| Real question | 25 | OP is actually asking a fitment question |
| Answerable | 25 | Maps to interfaces BikeQuiver models (mounts, axles, freehub…) |
| Recency | 20 | Fresh threads only; old replies are never seen |
| Under-answered | 15 | Few existing replies — your answer is needed |
| Visibility | 15 | Sub weight + post traction |

Threads older than `max_age_days` or with ≥ `well_answered_comments` replies are dropped.
Mid-scoring threads land in a **Borderline** section for manual review.
