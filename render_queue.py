"""Render the ranked lead queue as markdown + JSON. The human posts; this tool never does."""

import json
from datetime import datetime, timezone
from pathlib import Path

REPLY_GUIDELINES = """\
## Reply guidelines (read before posting anything)

1. **Answer the question fully first.** Value stands alone even if they never click a link.
2. **Mention BikeQuiver only where genuinely relevant**, at most once per thread — never a bare link drop.
3. **Disclose the connection every time**: e.g. *"full disclosure, it's my site."*
4. **Respect each community's self-promo rules.** When in doubt, answer without the link.
5. **Slow and sparse beats fast and frequent.** Most replies should carry no link at all.
6. **Post from an established, real account.** All replies are written and posted by a human.
"""


def _excerpt(text, limit=400):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "…"


def _lead_section(rank, c):
    why_parts = ", ".join(
        f"{cat} ({', '.join(hits[:3])})" for cat, hits in c["matched_parts"].items()
    ) or "no part terms matched"
    queries = ", ".join(sorted(set(c["matched_queries"])))
    s = c["subscores"]
    draft = c.get("draft_answer", "") or "_(no draft — write from scratch)_"
    return f"""\
### {rank}. [{c['title']}]({c['url']})

- **Score:** {c['triage_score']} (question {s['question']}, answerable {s['answerable']}, recency {s['recency']}, under-answered {s['under_answered']}, visibility {s['visibility']})
- **Source:** {c['source']} · {c['age_days']}d old · {c['num_comments']} comments · {c['score']} upvotes
- **Why it scored:** matched {queries}; parts: {why_parts}
- **Status:** `[ ]` skip · `[ ]` answered · `[ ]` watching

> {_excerpt(c['selftext']) or '(no body — title-only post)'}

**Suggested answer — DRAFT (verify, edit, post yourself):**

{draft}

---
"""


def render(keep, borderline, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    md_path = out_dir / f"leads-{date}.md"
    json_path = out_dir / f"leads-{date}.json"

    lines = [
        f"# Forum leads — {date}",
        "",
        f"{len(keep)} leads, {len(borderline)} borderline. "
        "**No auto-posting: every reply is reviewed, edited, and posted by a human.**",
        "",
        "| # | Score | Source | Title | Age | Comments |",
        "|---|-------|--------|-------|-----|----------|",
    ]
    for i, c in enumerate(keep, 1):
        lines.append(
            f"| {i} | {c['triage_score']} | {c['source']} | [{_excerpt(c['title'], 80)}]({c['url']}) "
            f"| {c['age_days']}d | {c['num_comments']} |"
        )
    lines.append("")

    for i, c in enumerate(keep, 1):
        lines.append(_lead_section(i, c))

    if borderline:
        lines.append("## Borderline (manual review)")
        lines.append("")
        for c in borderline:
            lines.append(
                f"- ({c['triage_score']}) [{_excerpt(c['title'], 100)}]({c['url']}) — "
                f"{c['source']}, {c['age_days']}d, {c['num_comments']} comments"
            )
        lines.append("")

    lines.append(REPLY_GUIDELINES)

    md_path.write_text("\n".join(lines))
    json_path.write_text(json.dumps({"date": date, "keep": keep, "borderline": borderline}, indent=2))
    return md_path, json_path
