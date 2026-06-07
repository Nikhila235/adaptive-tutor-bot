# app/orchestrator.py
from config import settings
from tools import web_search, safe_calculator
from sentiment import detect_emotion as _detect

# ---------- helpers ----------
def _is_mock(gen) -> bool:
    # Treat local/mock generators as "weak" so we can synthesize from web if needed
    return bool(getattr(gen, "_is_mock", False) or settings.gen_provider.lower() == "local")

def _safe_generate(generator, prompt: str) -> str:
    """Call the generator safely and avoid over-aggressive blanking."""
    try:
        out = generator(prompt)
        if not out or not isinstance(out, str):
            return ""
        text = out.strip()

        # Clamp repetitive long outputs only
        tokens = text.split()
        if len(tokens) > 40:
            unique_ratio = len(set(tokens)) / max(len(tokens), 1)
            if unique_ratio < 0.25:
                parts = [p.strip() for p in text.split(".") if p.strip()]
                return ". ".join(parts[:2]) + ("." if parts else "")
        return text
    except Exception:
        return ""

def _strategy_line(emotion: str) -> str:
    m = {
        "confusion": "I'll simplify it and include a concrete example.",
        "frustration": "Let's take it step-by-step; you’ve got this.",
        "confidence": "Great—I'll add a small challenge at the end.",
        "curiosity": "I’ll explain and then connect it to related ideas.",
        "neutral": "I’ll explain clearly and check understanding.",
    }
    return m.get(emotion or "neutral", m["neutral"])

def _badge(label: str) -> str:
    return f"<span style='background:#eef; border:1px solid #ccd; border-radius:6px; padding:2px 8px; font-size:0.85em;'>{label}</span>"

def _mk_link(title: str, url: str) -> str:
    title = (title or "Source").strip()
    url = (url or "").strip()
    if not url:
        return f"**{title}**"
    return f"[**{title}**]({url})"

def _web_citations_links(snips):
    if not snips:
        return "(no sources available)"
    parts = []
    for i, s in enumerate(snips):
        href = (s.get("href") or "").strip()
        label = f"web:{i}"
        parts.append(f"[{label}]({href})" if href else label)
    return ", ".join(parts)

def _wants_sources(q: str) -> bool:
    q = (q or "").lower()
    return any(k in q for k in ("source", "sources", "citations", "references", "links"))

# ---------- topic profiles ----------
_SECT_RULES_NUTRITION = {
    "benefits": [
        "benefit", "supports", "good for", "improve", "helps", "health", "omega", "ala",
        "fiber", "lignan", "antioxid", "cholesterol", "triglycer", "blood pressure",
        "gut", "microbiome", "satiety", "inflammation"
    ],
    "how": [
        "how to use", "how to eat", "use", "grind", "ground", "milled", "tablespoon",
        "add to", "sprinkle", "baking", "replace", "egg substitute", "store", "refrigerate",
        "apply", "massage", "scalp", "patch-test"
    ],
    "safety": [
        "safety", "caution", "avoid", "pregnan", "breastfeed", "interaction", "medication",
        "clotting", "blood sugar", "diabetes", "bowel", "blockage", "allergy", "rancid",
        "irritation", "dermatitis", "folliculitis", "acne"
    ],
}

_SECT_RULES_TECH = {
    "benefits": ["overview", "definition", "what is", "why", "purpose", "advantages", "use case"],
    "how": ["step", "process", "phase", "implementation", "example", "workflow", "algorithm",
            "inputs", "outputs", "design", "test", "deploy"],
    "safety": ["risk", "limitation", "pitfall", "anti-pattern", "trade-off", "cost", "failure"],
}

def _pick_rules(query: str):
    q = (query or "").lower()
    if any(k in q for k in ["benefits of", "oil", "hair", "skin", "seed", "flax", "coconut", "nutrition", "diet"]):
        return "nutrition", _SECT_RULES_NUTRITION
    if any(k in q for k in ["model", "algorithm", "software", "sdlc", "api", "database", "system",
                            "architecture", "design pattern", "binary tree", "bst", "sort"]):
        return "tech", _SECT_RULES_TECH
    return "nutrition", _SECT_RULES_NUTRITION

def _score_text(text: str, keywords: list[str]) -> int:
    t = (text or "").lower()
    return sum(1 for k in keywords if k in t)

# ---------- web synthesis (no links unless asked) ----------
def _pick_top(bucket, k=2):
    """Take up to k best items; if none score >0, still take the single best so we don't return blank."""
    top = sorted(bucket, reverse=True)[:k]
    pos = [b for b in top if b[0] > 0]
    return pos if pos else (top[:1] if top else [])

def _structured_web_answer(query: str, snips: list[dict], emotion: str, show_sources: bool = False) -> str:
    if not snips:
        return f"**{_strategy_line(emotion)}**\n\nI couldn’t retrieve results just now. Try again in a moment."

    profile, RULES = _pick_rules(query)
    buckets = {"benefits": [], "how": [], "safety": []}
    for i, s in enumerate(snips):
        title = s.get("title", "") or "Result"
        body = s.get("body", "") or ""
        href = s.get("href", "") or ""
        full = f"{title}. {body}"
        buckets["benefits"].append((_score_text(full, RULES["benefits"]), i, title, body, href))
        buckets["how"].append((_score_text(full, RULES["how"]), i, title, body, href))
        buckets["safety"].append((_score_text(full, RULES["safety"]), i, title, body, href))

    strategy = _strategy_line(emotion)
    benefits_heading = "Overview" if profile == "tech" else "Benefits"
    hows_heading = "Steps" if profile == "tech" else "How to use"
    safety_heading = "Pitfalls" if profile == "tech" else "Safety & caveats"

    benefits = _pick_top(buckets["benefits"])
    hows     = _pick_top(buckets["how"])
    safes    = _pick_top(buckets["safety"])

    sections = []

    def _render_section(heading: str, items: list[tuple], badge: str):
        if not items:
            return
        lines = []
        for score, i, title, body, href in items:
            snippet = (body or title).strip()
            if len(snippet) > 280:
                snippet = snippet[:277] + "…"
            if show_sources and href:
                lines.append(f"- {snippet} — {_mk_link(title, href)}  [`web:{i}`]")
            else:
                lines.append(f"- {snippet}")
        sections.append(f"### {heading} {_badge(badge)}\n" + "\n".join(lines))

    _render_section(benefits_heading, benefits, "overview")
    _render_section(hows_heading, hows, "practical")
    _render_section(safety_heading, safes, "read first")

    out = f"**{strategy}**\n\n" + ("\n\n".join(sections) if sections else "Here’s a concise explanation based on current information.")
    if show_sources:
        cite_str = _web_citations_links(snips)
        out += f"\n\n**Sources:** {cite_str}"
    return out

# ---------- query rewrite to avoid dictionary/Bubble.io traps ----------
def _rewrite_query_for_web(q: str) -> str:
    q = (q or "").strip()
    lowers = q.lower()
    for lead in ("explain ", "what is ", "define ", "meaning of "):
        if lowers.startswith(lead):
            q = q[len(lead):]
            lowers = q.lower()
            break
    if "bubble" in lowers and "sort" not in lowers:
        q = q + " sort algorithm"
    profile, _ = _pick_rules(q)
    if profile == "tech":
        q = f"{q} algorithm steps example complexity pseudocode"
    return q

# ---------- main entry ----------
def answer(query: str, generator, emotion: str | None = None, show_sources: bool = False) -> str:
    emotion = emotion or _detect(query)
    q = (query or "").lower().strip()

    # Calculator quick path
    if any(x in q for x in ["calculate", "calc ", "=", "+", "-", "*", "/", "sin(", "cos(", "log(", "sqrt("]):
        return f"**{_strategy_line(emotion)}**\n\n**Result:** {safe_calculator(q.replace('calculate', '').strip())}"

    # Web-enabled path (we won't show links unless asked)
    if settings.enable_web:
        q2 = _rewrite_query_for_web(query)
        snips = web_search(q2, k=settings.web_top_k)
        show_now = show_sources or _wants_sources(query)

        # If no strong LLM → synthesize from web snippets
        if _is_mock(generator):
            return _structured_web_answer(query, snips, emotion, show_sources=show_now)

        # LLM with web grounding (ask it not to include links)
        ctx = "\n".join([f"[web{i}] {s.get('title','')} — {s.get('body','')}" for i, s in enumerate(snips)])
        prompt = (
            "You are a helpful, concise tutor.\n\n"
            f"Question: {query}\n\n"
            f"User emotion: {emotion}\n"
            f"Teaching strategy: {_strategy_line(emotion)}\n\n"
            f"Web context:\n{ctx}\n\n"
            "Ignore dictionary-style definitions and brand forums. "
            "Provide a direct, well-structured explanation with clear steps and a short, concrete example. "
            "Do NOT include links or citations in the answer unless explicitly asked."
        )
        out = _safe_generate(generator, prompt)
        if not out:
            return _structured_web_answer(query, snips, emotion, show_sources=show_now)

        if show_now:
            cite_str = _web_citations_links(snips)
            return f"{out}\n\n**Sources:** {cite_str}"
        return out

    # No web: general LLM answer (no links)
    prompt = (
        "You are a helpful, concise tutor.\n\n"
        f"Question: {query}\n\n"
        f"User emotion: {emotion}\n"
        f"Teaching strategy: {_strategy_line(emotion)}\n\n"
        "Provide a direct, well-structured explanation with a short example. "
        "Do NOT include links or citations."
    )
    out = _safe_generate(generator, prompt)
    return out or f"**{_strategy_line(emotion)}**\n\nI can’t use a model right now. Enable web or configure a provider."
