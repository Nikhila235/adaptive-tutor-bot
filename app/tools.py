# app/tools.py
from typing import List, Dict

def safe_calculator(expr: str) -> str:
    """Tiny safe-ish calculator. Supports + - * / ^ and common funcs if numexpr present."""
    try:
        import numexpr as ne
        expr = (expr or "").replace("^", "**")
        val = ne.evaluate(expr).item()
        return str(val)
    except Exception:
        return "Sorry, I couldn't compute that."

def web_search(query: str, k: int = 3) -> List[Dict]:
    """Web search via duckduckgo-search. We do not show links unless asked."""
    try:
        from duckduckgo_search import DDGS
        out: List[Dict] = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=k):
                out.append({
                    "title": r.get("title", "") or "",
                    "body": r.get("body", "") or r.get("snippet", "") or "",
                    "href": r.get("href", "") or r.get("url", "") or "",
                })
        return out
    except Exception:
        return []

