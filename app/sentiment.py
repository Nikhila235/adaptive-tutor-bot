# app/sentiment.py
import re
from textblob import TextBlob

# --- keyword sets (extend anytime) ---
CONFUSION_KEYS = [
    r"\bi don['’]t get\b", r"\bdon['’]t get\b", r"\bconfus", r"\bnot sure\b",
    r"\bwhat('?s)? the difference\b", r"\bhow (do|does)\b", r"\bwhy\b",
    r"\bstuck\b", r"\bno matter how much\b", r"\bexplain\b", r"\bhelp\b"
]
FRUSTRATION_KEYS = [
    r"\bfrustrat", r"\bdriving me crazy\b", r"\bcan[’']t\b", r"\bcannot\b",
    r"\bhate\b", r"\bgive up\b", r"\bso hard\b", r"\bthis is (so )?annoying\b",
    r"\bfailed\b", r"\bagain\b"
]
CONFIDENCE_KEYS = [r"\beasy\b", r"\bgot it\b", r"\bi (already|think i) understand\b", r"\bthat was simple\b"]
CURIOSITY_KEYS  = [r"\bcurious\b", r"\bwonder\b", r"\bwhat if\b", r"\bexplore\b", r"\btell me more\b"]

def _norm(s: str) -> str:
    s = s.strip().lower()
    s = s.replace("’", "'").replace("“", '"').replace("”", '"')  # normalize quotes
    s = re.sub(r"\s+", " ", s)
    return s

def _match_any(s: str, patterns) -> bool:
    return any(re.search(p, s) for p in patterns)

def detect_emotion(user_input: str) -> str:
    """
    Hybrid detector:
    1) Rule-based keywords (more reliable for short student utterances)
    2) Polarity fallback via TextBlob
    3) Intensity tweak for repeated '!' or all-caps
    Returns one of: confusion | frustration | confidence | curiosity | neutral
    """
    if not user_input:
        return "neutral"

    text = _norm(user_input)

    # 1) rule-first detection
    if _match_any(text, FRUSTRATION_KEYS):
        return "frustration"
    if _match_any(text, CONFUSION_KEYS):
        return "confusion"
    if _match_any(text, CONFIDENCE_KEYS):
        return "confidence"
    if _match_any(text, CURIOSITY_KEYS):
        return "curiosity"

    # 2) polarity fallback
    try:
        polarity = TextBlob(user_input).sentiment.polarity  # [-1, 1]
    except Exception:
        polarity = 0.0

    # 3) intensity heuristics
    exclaim_boost = min(user_input.count("!"), 3) * 0.1
    caps_boost = 0.1 if re.search(r"\b[A-Z]{3,}\b", user_input) else 0.0
    neg_hint = exclaim_boost + caps_boost

    # final mapping
    if polarity < -0.15 or neg_hint >= 0.2:
        # choose frustration vs confusion by presence of “can’t/again/help/confused”
        if _match_any(text, [r"\bcan['’]?t\b", r"\bcannot\b", r"\bagain\b", r"\bdriving me crazy\b", r"\bfrustrat"]):
            return "frustration"
        return "confusion"
    if polarity > 0.25:
        return "confidence"  # “positive” tends to be relief or confidence in study context
    return "neutral"
