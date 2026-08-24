"""Score candidates 0-100 on the shared rubric; sort into keep / borderline / drop."""

import time

QUESTION_WORDS = ("will", "can", "does", "do", "is", "are", "what", "which", "how", "should")


def _match_part_terms(text, config):
    matched = {}
    for category, terms in config["part_terms"].items():
        hits = [t.strip() for t in terms if t.lower() in text]
        if hits:
            matched[category] = hits
    return matched


def _score_question(candidate, text):
    """0-25: is it a real fitment question?"""
    score = 0
    title = candidate["title"].lower()
    if "?" in candidate["title"] or "?" in candidate["selftext"]:
        score += 8
    if title.split()[:1] and title.split()[0] in QUESTION_WORDS:
        score += 5
    if any(q.startswith("search:") or q.startswith("new-sweep:") for q in candidate["matched_queries"]):
        score += 8
    if len(candidate["matched_queries"]) > 1:
        score += 4
    return min(score, 25)


def _score_answerable(matched_parts, config):
    """0-25: maps to a compatibility relationship BikeQuiver models?"""
    if not matched_parts:
        return 0
    score = 8
    tier1 = set(config["tier1_categories"])
    if any(cat in tier1 for cat in matched_parts):
        score += 12
    if len(matched_parts) > 1:
        score += 5
    return min(score, 25)


def _score_recency(candidate, max_age_days):
    """0-20: linear decay to zero at max_age_days."""
    age_days = (time.time() - candidate["created_utc"]) / 86400
    if age_days >= max_age_days:
        return 0
    return round(20 * (1 - age_days / max_age_days))


def _score_under_answered(candidate, well_answered):
    """0-15: fewer existing replies -> your answer is needed and seen."""
    n = candidate["num_comments"]
    if n >= well_answered:
        return 0
    return round(15 * (1 - n / well_answered))


def _score_visibility(candidate, config):
    """0-15: sub weight + post traction."""
    weight = config["subreddits"].get(candidate["subreddit"], 0.5)
    traction = min(candidate["score"], 20) / 20  # upvotes, capped
    return round(15 * (0.7 * weight + 0.3 * traction))


def triage(candidates, config):
    filters = config["filters"]
    keep, borderline, dropped = [], [], []

    for c in candidates:
        text = f"{c['title']} {c['selftext']}".lower()
        matched_parts = _match_part_terms(text, config)
        age_days = (time.time() - c["created_utc"]) / 86400

        subscores = {
            "question": _score_question(c, text),
            "answerable": _score_answerable(matched_parts, config),
            "recency": _score_recency(c, filters["max_age_days"]),
            "under_answered": _score_under_answered(c, filters["well_answered_comments"]),
            "visibility": _score_visibility(c, config),
        }
        c["subscores"] = subscores
        c["triage_score"] = sum(subscores.values())
        c["matched_parts"] = matched_parts
        c["age_days"] = round(age_days, 1)

        if age_days > filters["max_age_days"] or c["num_comments"] >= filters["well_answered_comments"]:
            dropped.append(c)
        elif c["triage_score"] >= filters["keep_threshold"]:
            keep.append(c)
        elif c["triage_score"] >= filters["borderline_low"]:
            borderline.append(c)
        else:
            dropped.append(c)

    keep.sort(key=lambda c: c["triage_score"], reverse=True)
    borderline.sort(key=lambda c: c["triage_score"], reverse=True)
    return keep, borderline, dropped
