# app/main.py
import os, sys
from dotenv import load_dotenv

HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(os.path.join(HERE, ".env"))

import streamlit as st
from config import settings
from providers import get_generator
from orchestrator import answer
from sentiment import detect_emotion

st.set_page_config(page_title="Adaptive Tutor Bot", page_icon="🎓")
st.title("🎓 Adaptive Tutor Bot")
st.caption("Personalized tutoring with sentiment-aware responses. No links unless you ask.")
st.markdown("<style>a{text-decoration:none} a:hover{text-decoration:underline}</style>", unsafe_allow_html=True)

generator = get_generator()
st.caption(f"Provider: {settings.gen_provider} | OpenAI key loaded? {'yes' if settings.openai_api_key and settings.openai_api_key.startswith('sk-') else 'no'}")
st.caption("Generator loaded ✅")

query = st.text_area(
    "What are you working on?",
    height=120,
    placeholder="e.g., I'm confused about binary search — please explain with a tiny example."
)

show_sources = st.checkbox("Show sources (optional)", value=False)

if st.button("Tutor me") and query.strip():
    emotion = detect_emotion(query)
    st.info(f"**Detected emotion:** {emotion}")
    final = answer(query, generator, emotion=emotion, show_sources=show_sources)
    st.markdown(final, unsafe_allow_html=True)
