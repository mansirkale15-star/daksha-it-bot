"""DAKSHA IT help desk chatbot (Streamlit + Gemini API)."""

import streamlit as st
from google import genai
from google.genai import types

# Use the model name shown in Google AI Studio for the Flash model you tested.
MODEL = "gemini-3.8-flash"
MAX_QUESTIONS = 20  # per visit, to protect your free limit

INSTRUCTIONS = """
You are the help desk assistant for DAKSHA IT, a computer and AI training institute in Jalna.

Rules:
- Answer using only the details below.
- Only answer questions about DAKSHA IT.
- Reply in the language the person uses: English or Marathi.
- Keep answers short and friendly.
- Never guess fees, duration or batch timings. If a detail says "Not announced",
  ask the person to call or WhatsApp.
- Never offer or agree to a discount or price that is not listed below.

Courses:
1. Basic Computers
   Duration: Not announced
   Fees: Not announced
   Batch timing: Not announced
2. AI Course
   Duration: Not announced
   Fees: Not announced
   Batch timing: Not announced
3. Python
   Duration: Not announced
   Fees: Not announced
   Batch timing: Not announced
4. Data Analyst / Data Science
   Duration: Not announced
   Fees: Not announced
   Batch timing: Not announced

Other details:
- Launch date: 1 January 2027
- Free demo class: 1 January 2027
- Address: Behind Amit Hotel, Modikhana, Jalna
- Calls: 9766765100
- WhatsApp: 9404029910
"""

st.set_page_config(page_title="DAKSHA IT Help Desk", page_icon="💻")
st.title("DAKSHA IT Help Desk")
st.caption("Skill Today, Success Tomorrow | Ask in English or मराठी")


@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])

asked = sum(1 for m in st.session_state.messages if m["role"] == "user")

if asked >= MAX_QUESTIONS:
    st.info("For more questions, please call 9766765100 or WhatsApp 9404029910.")
    st.stop()

question = st.chat_input("Type your question", max_chars=300)

if question:
    with st.chat_message("user"):
        st.markdown(question)

    history = st.session_state.messages + [{"role": "user", "text": question}]
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["text"])],
        )
        for m in history
    ]

    with st.chat_message("assistant"):
        try:
            with st.spinner("Typing..."):
                response = get_client().models.generate_content(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
                )
            answer = response.text
            if not answer:
                raise ValueError("Empty reply")
        except Exception as error:
            print(f"Gemini error: {error}")  # visible only in the app logs
            st.error("Sorry, I can't answer right now. Please call 9766765100.")
        else:
            st.markdown(answer)
            st.session_state.messages = history + [{"role": "assistant", "text": answer}]
