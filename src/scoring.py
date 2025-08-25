import re
from datetime import datetime, timezone

MONEY_RX = re.compile(r"(?i)(\$\s?\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+(?:\.\d+)?\s?(?:USD|dollars))")
DEADLINE_RX = re.compile(r"(?i)(deadline|due\s+date|submissions\s+due|proposals\s+due|closing\s+date)")

def contains_any(text, words):
    t = text.lower()
    return any(w.lower() in t for w in words)

def score_item(item, kw):
    text = " ".join([item.get("title",""), item.get("summary","")])
    labels = []

    funding_score = 0
    if contains_any(text, kw.get("funding_signals", [])):
        funding_score += 1.0
        labels.append("Funding")
    if MONEY_RX.search(text):
        funding_score += 0.4
    if DEADLINE_RX.search(text):
        funding_score += 0.4

    cte_score = 0
    if contains_any(text, kw.get("cte_stem", [])):
        cte_score += 1.0
        labels.append("CTE/STEM")

    recency = 0
    dt = item.get("published_dt")
    if dt:
        age_days = max(0, (datetime.now(dt.tzinfo or timezone.utc) - dt).days)
        if age_days <= 7:
            recency = 0.5
        elif age_days <= 30:
            recency = 0.2

    score = 1.5*funding_score + 1.0*cte_score + recency
    return score, labels
