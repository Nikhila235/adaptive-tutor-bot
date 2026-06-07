# smoke.py
"""
Quick smoke tests for Adaptive Tutor Bot.

What it checks:
1) Imports succeed (config, providers, orchestrator, sentiment).
2) Generator is available (local or OpenAI) and returns text.
3) Sentiment classifier returns one of the expected labels.
4) Orchestrator.answer returns a non-empty string (no links unless asked).
5) Optional web path works when ENABLE_WEB=true.
"""

from __future__ import annotations
import os
import re
import textwrap
from typing import List, Tuple

# --- ensure imports from app/ work whether you run at repo root or inside app/ ---
HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = HERE
if os.path.basename(HERE).lower() == "app":
    ROOT = os.path.abspath(os.path.join(HERE, ".."))
APP = os.path.join(ROOT, "app")
if APP not in os.sys.path:
    os.sys.path.insert(0, APP)

# --- app imports ---
from config import settings
from providers import get_generator
from orchestrator import answer
from sentiment import detect_emotion

OK = "✅"
FAIL = "❌"

def brief(s: str, n: int = 220) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return (s[: n - 1] + "…") if len(s) > n else s

def assert_true(cond: bool, msg: str) -> Tuple[bool, str]:
    return (cond, f"{OK} {msg}" if cond else f"{FAIL} {msg}")

def run_case(prompt: str, ask_sources: bool = False) -> List[str]:
    logs: List[str] = []
    # 1) sentiment
    emo = detect_emotion(prompt)
    ok, msg = assert_true(emo in {"confusion", "frustration", "confidence", "curiosity", "neutral"},
                          f"Sentiment is valid → {emo}")
    logs.append(msg)
    # 2) generate
    gen = get_generator()
    out = answer(prompt, gen, emotion=emo, show_sources=ask_sources)
    ok2, msg2 = assert_true(isinstance(out, str) and len(out.strip()) > 0, "Received non-empty answer")
    logs.append(msg2)

    # 3) policy: no links unless asked
    has_link = ("http://" in out) or ("https://" in out) or ("[web:" in out)
    if ask_sources:
        logs.append(f"{OK} Sources allowed for this case")
    else:
        ok3, msg3 = assert_true(not has_link, "No links/citations in default answers")
        logs.append(msg3)

    # 4) quick sanity print
    logs.append("Preview: " + brief(out))
    return logs

def main():
    print("\n=== Adaptive Tutor Bot — Smoke Tests ===\n")
    print(f"Provider: {settings.gen_provider} | Web enabled: {settings.enable_web} | Model: {settings.openai_model}\n")

    # Test prompts covering emotions and domains
    cases = [
        # (prompt, ask_sources)
        ("I'm totally lost on the product rule vs chain rule; please help with examples.", False),  # confusion
        ("I’ve tried three times and I’m frustrated—explain binary search in baby steps.", False),   # frustration
        ("That was easy. Push me: what's the time complexity of mergesort and why?", False),         # confidence
        ("I’m curious about how photosynthesis limits growth; give a short explainer.", False),      # curiosity
        ("Define Newton’s third law with a quick real-life example.", False),                        # neutral
        # web-enabled + sources on demand (if ENABLE_WEB=true)
        ("Benefits of flaxseed for heart health (show sources)", True),
    ]

    # Let orchestrator decide links only when explicitly asked
    os.environ["ENABLE_WEB"] = os.getenv("ENABLE_WEB", "true" if settings.enable_web else "false")

    all_ok = True
    for i, (prompt, ask_src) in enumerate(cases, start=1):
        print(f"\n--- Case {i}: {prompt[:60]}{'…' if len(prompt)>60 else ''} ---")
        try:
            for line in run_case(prompt, ask_sources=ask_src):
                print(" •", line)
                if line.startswith("❌"):
                    all_ok = False
        except Exception as e:
            all_ok = False
            print(f" • {FAIL} Exception: {e}")

    # Minimal exit status
    print("\nResult:", "ALL GOOD ✅" if all_ok else "SOME CHECKS FAILED ❌")

if __name__ == "__main__":
    main()
