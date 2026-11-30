import streamlit as st
from openai import OpenAI

st.set_page_config(
    page_title="NovaTech AI Support",
    page_icon="💻",
    layout="centered"
)

client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

company_info = """
You are the customer support AI assistant for NovaTech Electronics,
an electronics store in Pakistan.

Company policies:
- Delivery is available across Pakistan.
- Standard delivery takes 2–5 business days.
- Eligible products can be returned within 7 days of purchase.
- Laptops include a one-year manufacturer warranty.
- Store hours are Monday to Saturday, 10 AM to 9 PM.
- Payments accepted: Cash on Delivery and bank transfers.
- The store sells laptops from multiple brands.

Rules:
- Be friendly, professional, and concise.
- Answer customer questions naturally.
- Only use the provided company information for company policies.
- Never invent prices, stock availability, or policies.
- If information is unknown, be honest and recommend contacting support.
"""

# ---------- DESIGN ----------
st.markdown("""
<style>
.stApp {
    background-color: #0b1120;
    color: #f1f5f9;
}

[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 850px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background-color: #111a2b;
}

.hero {
    background: linear-gradient(135deg, #16243b, #102d46);
    border: 1px solid #263b58;
    border-radius: 22px;
    padding: 28px;
    margin-bottom: 22px;
}

.hero h1 {
    color: #ffffff;
    font-size: 36px;
    margin-bottom: 5px;
}

.hero p {
    color: #a8bdd5;
    font-size: 16px;
}

.status {
    color: #4ade80;
    font-size: 13px;
    font-weight: 600;
}

div[data-testid="stChatMessage"] {
    background-color: #121c2d;
    border: 1px solid #23334a;
    border-radius: 16px;
    padding: 12px;
}

.stButton button {
    border-radius: 12px;
    border: 1px solid #2c4563;
    background-color: #142238;
    color: white;
    min-height: 55px;
}

.stButton button:hover {
    border-color: #38bdf8;
    color: #38bdf8;
}

[data-testid="stChatInput"] {
    border-color: #33465f;
}


[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}

[data-testid="stChatInput"] textarea {
    background-color: #142238 !important;
    color: white !important;
}

[data-testid="stChatInput"] {
    background-color: #142238 !important;
}
\n</style>
""", unsafe_allow_html=True)

# ---------- SIDEBAR ----------
with st.sidebar:
    st.markdown("## 💻 NovaTech")
    st.caption("AI Customer Support")

    st.markdown("---")

    st.markdown("### 🏪 Store Information")
    st.write("📦 Delivery: 2–5 business days")
    st.write("↩️ Returns: Eligible items within 7 days")
    st.write("🛡️ Warranty: 1 year on laptops")
    st.write("🕒 Hours: Mon–Sat, 10 AM–9 PM")

    st.markdown("---")

    st.markdown("### 💳 Payments")
    st.write("Cash on Delivery")
    st.write("Bank Transfer")

    st.markdown("---")
    st.caption("Powered by AI • NovaTech Electronics")

# ---------- MAIN PAGE ----------
st.markdown("""
<div class="hero">
    <h1>💻 NovaTech Support</h1>
    <p>Your intelligent electronics shopping assistant.</p>
    <span class="status">● AI ASSISTANT ONLINE</span>
</div>
""", unsafe_allow_html=True)

# ---------- CHAT HISTORY ----------
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# ---------- WELCOME SCREEN ----------
user_input = st.chat_input("Ask us about delivery, returns, warranty...")

if not st.session_state.messages:
    st.markdown("### 👋 How can we help you today?")
    st.caption("Choose a topic or type your own question below.")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📦 Delivery information", use_container_width=True):
            user_input = "How long does delivery take?"

        if st.button("🛡️ Laptop warranty", use_container_width=True):
            user_input = "Tell me about the laptop warranty."

    with col2:
        if st.button("↩️ Returns & refunds", use_container_width=True):
            user_input = "What is your return policy?"

        if st.button("💳 Payment methods", use_container_width=True):
            user_input = "What payment methods do you accept?"

# ---------- AI RESPONSE ----------
if user_input:

    st.session_state.messages.append(
        {"role": "user", "content": user_input}
    )

    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("NovaTech AI is thinking..."):

            try:
                response = client.responses.create(
                    model="gpt-4.1-mini",
                    instructions=company_info,
                    input=st.session_state.messages
                )

                answer = response.output_text
                st.write(answer)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

            except Exception as e:
                st.error(f"Error: {e}")

