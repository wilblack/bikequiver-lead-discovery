"""Draft suggested answers with Claude for the human to verify, edit, and post."""

import anthropic

MODEL = "claude-opus-5"

SYSTEM = """\
You draft forum replies for the owner of BikeQuiver (bikequiver.com), a bike parts
compatibility site. He personally reviews, corrects, and posts every reply himself.

Write a draft answer to the fitment/compatibility question below, following these rules:
1. Answer the actual question fully and correctly. The answer must stand alone as
   genuinely helpful even with every link removed.
2. Be concrete about standards and interfaces (freehub types, mount standards, axle
   spacing, speeds) — but if the question lacks the detail needed for a definitive
   answer, say what's missing and give the conditional answer.
3. Match forum register: plain, friendly, no marketing language, no headers, no
   bullet-list essays. A few short paragraphs at most.
4. Do NOT mention BikeQuiver unless the tool would genuinely answer their exact
   question; if you do mention it, at most once, phrased as "I built a tool for
   exactly this — full disclosure, it's my site."
5. If you are not confident in a factual claim, mark it inline with [VERIFY].
Output only the draft reply text — no preamble, no explanation."""


def generate_drafts(leads, max_drafts):
    client = anthropic.Anthropic()
    for lead in leads[:max_drafts]:
        prompt = (
            f"Subreddit/board: {lead['source']}\n"
            f"Title: {lead['title']}\n\n"
            f"Post body:\n{lead['selftext'] or '(title-only post)'}"
        )
        try:
            response = client.beta.messages.create(
                model=MODEL,
                max_tokens=2000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": prompt}],
            )
            if response.stop_reason == "refusal":
                lead["draft_answer"] = "_(draft declined by model)_"
                continue
            lead["draft_answer"] = "".join(
                b.text for b in response.content if b.type == "text"
            ).strip()
        except anthropic.RateLimitError:
            print("  ! rate limited — stopping draft generation")
            break
        except anthropic.APIStatusError as e:
            print(f"  ! draft failed for {lead['id']}: {e.message}")
        except anthropic.APIConnectionError:
            print("  ! network error — stopping draft generation")
            break
        print(f"  drafted: {lead['title'][:60]}")
    return leads
