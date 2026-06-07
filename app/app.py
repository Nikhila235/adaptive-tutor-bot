import streamlit as st
from main import get_answer  # your existing tutor logic

st.title("🎓 Adaptive Tutor Bot")
st.write("Personalized tutoring with sentiment-aware responses")

user_input = st.text_input("Ask me something:")
if user_input:
    response = get_answer(user_input)
    st.write(response)
