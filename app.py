"""DAKSHA IT help desk chatbot (Streamlit + Gemini API)."""

import base64
import io
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

# The first model is the fastest. The second is used only if the first fails.
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
MAX_QUESTIONS = 20  # typed questions per visit, to protect your free limit
NAVY = "#00234E"  # from the DAKSHA IT logo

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

# Ready-made answers for the quick buttons: instant, and they use no API limit.
# If you change a detail above, change it here too.
QUICK = {
    "Our courses": "We offer:\n- Basic Computers\n- AI Course\n- Python\n- Data Analyst / Data Science",
    "Free demo class": "Yes! Our **free demo class** is on **1 January 2027**. See you there!",
    "Address": "📍 Behind Amit Hotel, Modikhana, Jalna",
    "Contact us": "📞 Call: 9766765100\n\n💬 WhatsApp: [9404029910](https://wa.me/919404029910)",
    "मराठीत कोर्स": "आमचे कोर्स:\n- बेसिक कॉम्प्युटर\n- AI कोर्स\n- Python\n- डेटा ॲनालिस्ट / डेटा सायन्स",
}
LIMIT_TEXT = "For more questions, please call 9766765100 or WhatsApp 9404029910."
WELCOME = "नमस्कार! 👋 Welcome to **DAKSHA IT**. Ask me about our courses, demo class or address."


@st.cache_resource
def get_logo():
    """Return the D mark (for avatars) and the same mark as base64 (for the header)."""
    logo = Image.open("logo.png").convert("RGB")
    w, h = logo.size
    # cut out only the D (not the text under it) and centre it on a navy square
    d = logo.crop((int(w * 0.23), int(h * 0.15), int(w * 0.76), int(h * 0.66)))
    mark = Image.new("RGB", (int(d.width * 1.4),) * 2, logo.getpixel((5, 5)))
    mark.paste(d, ((mark.width - d.width) // 2, (mark.height - d.height) // 2))
    mark = mark.resize((160, 160))
    buffer = io.BytesIO()
    mark.save(buffer, format="PNG")
    return mark, base64.b64encode(buffer.getvalue()).decode()


@st.cache_resource
def get_client():
    return genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=20_000),  # give up after 20 seconds
    )


def stream_reply(history):
    """Yield the reply piece by piece, so text appears while it is being written."""
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["text"])],
        )
        for m in history[-7:]  # recent messages only, starting with a question
    ]
    config = types.GenerateContentConfig(
        system_instruction=INSTRUCTIONS, max_output_tokens=800
    )
    for model in MODELS:
        sent = False
        try:
            for chunk in get_client().models.generate_content_stream(
                model=model, contents=contents, config=config
            ):
                if chunk.text:
                    sent = True
                    yield chunk.text
            if sent:
                return
        except Exception as error:
            print(f"Gemini error ({model}): {error}")  # visible only in the app logs
            if sent:
                yield "\n\n_(Reply was cut off. Please ask again.)_"
                return
    yield "Sorry, I can't answer right now. Please call 9766765100."


def drop_unanswered():
    """Remove a question left without a reply (the visitor tapped again while waiting)."""
    messages = st.session_state.messages
    if messages and messages[-1]["role"] == "user":
        messages.pop()


def quick_reply(label):
    drop_unanswered()
    st.session_state.messages += [
        {"role": "user", "text": label},
        {"role": "assistant", "text": QUICK[label]},
    ]


def ask():
    """Save the typed question before the page redraws."""
    question = (st.session_state.question or "").strip()
    if not question:
        return
    drop_unanswered()
    if st.session_state.asked >= MAX_QUESTIONS:
        st.session_state.messages += [
            {"role": "user", "text": question},
            {"role": "assistant", "text": LIMIT_TEXT},
        ]
        return
    st.session_state.asked += 1
    st.session_state.messages.append({"role": "user", "text": question})


def reset_chat():
    st.session_state.messages = []  # the question count stays, so the limit holds


mark, mark_b64 = get_logo()
st.set_page_config(page_title="DAKSHA IT Help Desk", page_icon=mark)

CSS = """
<style>
header[data-testid="stHeader"], footer {display: none;}

/* White column painted on the page itself, so it never ends, however long the chat is */
.stApp {background: linear-gradient(90deg, #E9EEF6 calc(50% - 250px), #fff calc(50% - 250px),
    #fff calc(50% + 250px), #E9EEF6 calc(50% + 250px));}
.stMainBlockContainer {max-width: 500px; padding: 0 1rem 1rem;}

/* Header */
div:has(> .st-key-top) {position: sticky; top: 0; z-index: 99;}
.st-key-top {background: NAVY; margin: 0 -1rem; width: calc(100% + 2rem) !important;
    max-width: none; padding: .6rem 1rem; border-radius: 0 0 18px 18px;
    flex-wrap: nowrap; gap: .5rem;}
.st-key-top > div:first-child {flex: 1 1 auto; min-width: 0;}
.st-key-top > div:not(:first-child) {flex: 0 0 auto; width: auto !important;}
.brand {display: flex; align-items: center; gap: .7rem; color: #fff; line-height: 1.35;}
.brand img {width: 44px; height: 44px; border-radius: 50%; border: 2px solid #ffffff55;}
.brand b {display: block; font-size: 1.05rem; letter-spacing: .04em;}
.brand small {color: #C9D6EA; white-space: nowrap;}
.brand small::before {content: "● "; color: #3DDC84;}
.st-key-top button, .st-key-top a {background: transparent; color: #fff !important;
    border: 1px solid #ffffff66; border-radius: 999px; min-height: 2.5rem; padding: 0 .85rem;}
.st-key-top button:hover, .st-key-top a:hover {background: #ffffff22; border-color: #fff;}

/* Messages */
.note {text-align: center; color: #5B6B82; font-size: .8rem;}
[data-testid="stChatMessage"] {background: transparent; padding: 0; gap: .5rem;}
[data-testid="stChatMessage"] img {border-radius: 50%;}
[data-testid="stChatMessageContent"] {flex: 0 1 auto; width: fit-content; max-width: 85%;
    margin: 0 auto 0 0 !important; background: #EEF2F8; color: #10233F;
    padding: .65rem .9rem; border-radius: 4px 16px 16px 16px; overflow-wrap: anywhere;}
[data-testid="stChatMessageContent"] * {color: #10233F;}
[class*="st-key-user"] [data-testid="stChatMessage"] {justify-content: flex-end;}
[class*="st-key-user"] [data-testid="stChatMessage"] > :first-child {display: none;}
[class*="st-key-user"] [data-testid="stChatMessageContent"] {background: NAVY;
    margin: 0 0 0 auto !important; border-radius: 16px 4px 16px 16px;}
[class*="st-key-user"] [data-testid="stChatMessageContent"] * {color: #fff;}
[data-stale="true"]:has(.st-key-chips), .st-key-chips [data-stale="true"] {display: none;}

/* Quick buttons */
.st-key-chips button {border: 1.5px solid NAVY; color: NAVY; background: #fff;
    border-radius: 999px; min-height: 2.4rem; padding: .2rem .9rem; white-space: nowrap;}
.st-key-chips button:active {background: NAVY; color: #fff; border-color: NAVY;}
@media (hover: hover) {
    .st-key-chips button:hover {background: NAVY; color: #fff; border-color: NAVY;}
}

/* Message box: colours are fixed so it stays readable on phones in dark mode */
[data-testid="stBottom"], [data-testid="stBottom"] > div {background: transparent;}
[data-testid="stBottomBlockContainer"] {max-width: 500px; background: #fff;
    padding: .5rem 1rem calc(.8rem + env(safe-area-inset-bottom));}
[data-testid="stChatInput"] > div {border-radius: 26px; background: #EEF2F8;
    border: 1px solid #C9D3E3;}
[data-testid="stChatInput"] div {background-color: transparent;}
[data-testid="stChatInput"] textarea {font-size: 16px; color: #10233F !important;
    -webkit-text-fill-color: #10233F; caret-color: NAVY;}
[data-testid="stChatInput"] textarea::placeholder {color: #5B6B82 !important;
    -webkit-text-fill-color: #5B6B82;}
[data-testid="stChatInputSubmitButton"] {background: NAVY !important; border-radius: 50%;}
[data-testid="stChatInputSubmitButton"] svg {color: #fff; fill: #fff;}

/* Phones */
@media (max-width: 520px) {
    .stApp {background: #fff;}
    .stMainBlockContainer, [data-testid="stBottomBlockContainer"] {
        padding-left: .75rem; padding-right: .75rem;}
    .st-key-top {margin: 0 -.75rem; width: calc(100% + 1.5rem) !important;}
    [data-testid="stChatMessageContent"] {max-width: 88%;}
    /* one swipeable row instead of three rows of buttons */
    .st-key-chips {flex-wrap: nowrap; overflow-x: auto; justify-content: flex-start;
        scrollbar-width: none; padding-bottom: 2px;}
    .st-key-chips > div {flex: 0 0 auto; width: auto !important;}
}
/* Very small phones */
@media (max-width: 360px) {
    .brand {gap: .45rem;} .brand img {width: 34px; height: 34px;}
    .brand b {font-size: .9rem;} .brand small {font-size: .65rem;}
    .st-key-top button, .st-key-top a {padding: 0 .55rem; font-size: .8rem;}
    .st-key-top a p {font-size: .8rem;}
}
</style>
"""
st.html(CSS.replace("NAVY", NAVY))

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.asked = 0

with st.container(key="top", horizontal=True, vertical_alignment="center"):
    st.html(
        f'<div class="brand"><img src="data:image/png;base64,{mark_b64}" alt="DAKSHA IT">'
        "<div><b>DAKSHA IT</b><small>Online · Help Desk</small></div></div>"
    )
    st.link_button("WhatsApp", "https://wa.me/919404029910")
    st.button("↻", on_click=reset_chat, help="Start a new chat")

today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y")
st.html(f'<div class="note">ज्ञानं वै श्रेष्ठतमं कर्म<br>{today}</div>')


def show(role, index):
    """Return a chat bubble for the user or the bot."""
    box = st.container(key=f"{role}-{index}")
    return box.chat_message(role, avatar=mark if role == "assistant" else None)


with show("assistant", "welcome"):
    st.markdown(WELCOME)
for i, message in enumerate(st.session_state.messages):
    with show(message["role"], i):
        st.markdown(message["text"])

st.chat_input("Type in English or मराठी...", key="question", max_chars=300, on_submit=ask)

messages = st.session_state.messages
if messages and messages[-1]["role"] == "user":  # a typed question is waiting
    with show("assistant", len(messages)):
        answer = st.write_stream(stream_reply(messages))
    messages.append({"role": "assistant", "text": answer})

with st.container(key="chips", horizontal=True, horizontal_alignment="right"):
    for label in QUICK:
        st.button(label, on_click=quick_reply, args=(label,))
