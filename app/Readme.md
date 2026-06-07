# 🎓 Adaptive Tutor Bot
ChatGPT-style tutor with **sentiment-aware** responses and **no links unless asked**. Optional web mode.

## Features
- Detects emotions (confusion, frustration, curiosity, stress, joy, boredom, neutral)
- Adjusts tone & teaching strategy based on emotion
- Keeps answers clean (no links) unless user asks “sources please”
- Optional web search fallback (ENABLE_WEB=true)

## Quickstart (Windows)
```bat
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
:: edit .env and add your real OPENAI_API_KEY
python -m streamlit run app\main.py
