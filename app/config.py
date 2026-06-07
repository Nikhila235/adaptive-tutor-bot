# app/config.py
import os

class Settings:
    # Which generator to use ("openai" or "local")
    gen_provider: str = os.getenv("GEN_PROVIDER", "openai")

    # OpenAI key (env var takes priority; fallback is hard-coded for fast demo)
    # ❗ Replace the placeholder with your real key or leave it to use the env var.
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # Web usage (we still won’t show links unless user asks)
    enable_web: bool = os.getenv("ENABLE_WEB", "false").lower() == "true"
    web_top_k: int = int(os.getenv("WEB_TOP_K", "3"))

settings = Settings()
