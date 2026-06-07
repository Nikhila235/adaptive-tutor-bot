# app/providers.py
import os
from config import settings

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

try:
    import anthropic as anthropic_lib
except Exception:
    anthropic_lib = None

try:
    from transformers import pipeline
except Exception:
    pipeline = None


def get_generator():

    # --- Anthropic Claude path ---
    if settings.gen_provider.lower() == "anthropic" and anthropic_lib is not None:
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        client = anthropic_lib.Anthropic(api_key=api_key)

        def _gen(prompt: str) -> str:
            try:
                resp = client.messages.create(
                    model="claude-sonnet-4-5",
                    max_tokens=1000,
                    messages=[{"role": "user", "content": prompt}]
                )
                return resp.content[0].text.strip()
            except Exception as e:
                return f"[anthropic_error] {type(e).__name__}: {e}"
        _gen._is_mock = False
        return _gen

    # --- OpenAI path ---
    if settings.gen_provider.lower() == "openai" and settings.openai_api_key and OpenAI is not None:
        client = OpenAI(api_key=settings.openai_api_key)
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        def _gen(prompt: str) -> str:
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "You are a concise, helpful tutor. Do not include links unless asked."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                    timeout=30,
                )
                return resp.choices[0].message.content.strip()
            except Exception as e:
                return f"[openai_error] {type(e).__name__}: {e}"
        _gen._is_mock = False
        return _gen

    # --- Safe mock ---
    def _gen(prompt: str) -> str:
        return "Here's a concise explanation based on current information."
    _gen._is_mock = True
    return _gen