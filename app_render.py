import streamlit as st
import csv
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from datetime import datetime
from openai import OpenAI

st.set_page_config(page_title="NovaTech Support", page_icon="💻", layout="wide")


def get_setting(environment_name, local_section=None, local_name=None, default=None):
    """Read a Render environment variable, with local secrets.toml fallback."""
    value = os.getenv(environment_name)
    if value:
        return value

    try:
        if local_section:
            return st.secrets[local_section][local_name or environment_name]
        return st.secrets[environment_name]
    except (KeyError, FileNotFoundError):
        return default


openai_api_key = get_setting("OPENAI_API_KEY")
if not openai_api_key:
    st.error("OpenAI API key is missing. Add OPENAI_API_KEY in Render Environment Variables.")
    st.stop()

client = OpenAI(api_key=openai_api_key)


def send_inquiry_email(customer_name, customer_email, category, issue, submitted_at):
    """Send a new-inquiry notification using Render variables or local secrets.toml."""
    sender = get_setting("SENDER_EMAIL", "email", "sender_email")
    app_password = get_setting("SENDER_APP_PASSWORD", "email", "sender_app_password")
    receiver = get_setting("RECEIVER_EMAIL", "email", "receiver_email")
    smtp_server = get_setting("SMTP_SERVER", "email", "smtp_server", "smtp.gmail.com")
    smtp_port = int(get_setting("SMTP_PORT", "email", "smtp_port", "587"))

    if not sender or not app_password or not receiver:
        raise ValueError(
            "Email settings are incomplete. Check SENDER_EMAIL, "
            "SENDER_APP_PASSWORD, and RECEIVER_EMAIL."
        )

    message = EmailMessage()
    message["Subject"] = f"New NovaTech inquiry: {category}"
    message["From"] = sender
    message["To"] = receiver
    message.set_content(
        "A new customer inquiry has been submitted.\\n\\n"
        f"Date: {submitted_at}\\n"
        f"Customer: {customer_name}\\n"
        f"Customer email: {customer_email}\\n"
        f"Category: {category}\\n\\n"
        "Issue description:\\n"
        f"{issue}\\n"
    )

    context = ssl.create_default_context()
    with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(sender, app_password)
        server.send_message(message)


COMPANY_INFO = """
You are NovaTech Electronics' customer support chatbot.
Be friendly, professional, helpful, and concise. Answer using ONLY confirmed information.
Never invent policies, prices, stock, specifications, or promises.
DELIVERY: Across Pakistan; typical delivery time 2–5 business days; never guarantee arrival dates.
RETURNS: Eligible products may be returned within 7 days of purchase. Do not assume every product is eligible. Never promise refunds or approve a return.
WARRANTY: Laptops have a 1-year manufacturer warranty. Do not assume coverage. Never promise free repairs, replacements, or compensation. Assessments are handled by the manufacturer or support team.
PAYMENTS: Cash on Delivery (COD) and bank transfer.
STORE HOURS: Monday to Saturday, 10 AM to 9 PM.
PRODUCTS: Multiple laptop brands are sold. Stock, prices, exact specifications, and availability are not confirmed.
Never make up information or guarantee refunds, repairs, replacements, or delivery dates. Keep returns and warranties separate. If information is unknown, say so clearly. Recommend contacting support for individual cases. Never claim an inquiry has been sent unless it actually has. Politely redirect unrelated questions to NovaTech customer support.
Answer directly, be empathetic, and keep responses concise.
"""

FAQS = [
    "What is your delivery policy?",
    "Can I return a laptop?",
    "What warranty do laptops have?",
    "What payment methods do you accept?",
]
CATEGORIES = ["Delivery", "Returns / Refunds", "Warranty", "Damaged Product",
              "Order Issue", "Product Question", "Other"]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#f5f7fb;color:#17233c;}
[data-testid="stHeader"] {background:rgba(245,247,251,.92);}
[data-testid="stSidebar"] {background:#101d36;border-right:1px solid #20304e;}
[data-testid="stSidebar"] * {color:#eef3ff !important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#cbd6eb !important;line-height:1.65;}
.hero {background:linear-gradient(120deg,#101d36 0%,#1b3764 65%,#245c9d 100%);padding:30px 32px;border-radius:22px;color:white;margin:4px 0 22px;box-shadow:0 12px 30px rgba(20,43,78,.12);}
.hero h1 {color:white !important;font-size:30px !important;font-weight:800 !important;margin:0 0 6px !important;letter-spacing:-.7px;}
.hero p {color:#d8e6fb !important;margin:0 !important;font-size:14px;}
.eyebrow {color:#8fc5ff;text-transform:uppercase;letter-spacing:1.5px;font-size:10px;font-weight:800;margin-bottom:8px;}
.section-heading {color:#17233c;font-size:21px;font-weight:800;margin:4px 0 3px;}
.muted {color:#71809a;font-size:13px;margin-bottom:15px;}
.info-tile {background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:11px 12px;margin:10px 0;}
.info-label {color:#91a9cd;font-size:10px;text-transform:uppercase;letter-spacing:1px;font-weight:700;margin-bottom:3px;}
.info-value {color:#f4f7ff;font-size:13px;font-weight:600;}
div[data-testid="stTabs"] button {font-weight:700;color:#53627b;}
div[data-testid="stTabs"] button[aria-selected="true"] {color:#246fd0;}
div[data-testid="stChatMessage"] {background:white;border:1px solid #e7ecf4;border-radius:16px;padding:13px 16px;box-shadow:0 4px 14px rgba(22,42,74,.035);}
div[data-testid="stForm"] {background:white;border:1px solid #e5ebf4;border-radius:18px;padding:22px;box-shadow:0 6px 22px rgba(22,42,74,.045);}
.stButton > button,.stFormSubmitButton > button {border-radius:11px;font-weight:700;border:1px solid #dce5f2;min-height:42px;}
.stButton > button[kind="primary"],.stFormSubmitButton > button[kind="primary"] {background:#246fd0;border-color:#246fd0;color:white;}
[data-testid="stMetric"] {background:white;border:1px solid #e6ecf4;border-radius:14px;padding:12px 15px;}
footer,#MainMenu {visibility:hidden;}
@media(max-width:700px){.hero{padding:22px 20px;border-radius:16px}.hero h1{font-size:24px !important;}}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("""
    <div style="padding:12px 2px 18px">
      <div style="font-size:12px;letter-spacing:1.6px;color:#8fbfff;font-weight:800">NOVATECH ELECTRONICS</div>
      <div style="font-size:22px;font-weight:800;color:white;margin-top:5px">Support Centre</div>
      <div style="font-size:12px;color:#aebed8;margin-top:4px">We're here to help.</div>
    </div>
    <div class="info-tile"><div class="info-label">Delivery</div><div class="info-value">2–5 business days across Pakistan</div></div>
    <div class="info-tile"><div class="info-label">Returns</div><div class="info-value">Eligible items within 7 days</div></div>
    <div class="info-tile"><div class="info-label">Laptop warranty</div><div class="info-value">1-year manufacturer warranty</div></div>
    <div class="info-tile"><div class="info-label">Store hours</div><div class="info-value">Mon–Sat · 10 AM–9 PM</div></div>
    <div class="info-tile"><div class="info-label">Payment methods</div><div class="info-value">Cash on Delivery · Bank transfer</div></div>
    """, unsafe_allow_html=True)
    if st.button("🗑️  Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.markdown("<div style='margin-top:26px;padding-top:14px;border-top:1px solid #2b3c5c;color:#8fa2c2;font-size:11px'>NOVATECH SUPPORT<br>Customer assistance portal</div>", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="eyebrow">CUSTOMER CARE · NOVATECH ELECTRONICS</div>
  <h1>How can we help you today?</h1>
  <p>Get quick answers or send a message to our customer support team.</p>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

chat_tab, inquiry_tab = st.tabs(["💬  AI Chat", "✉️  Submit an Inquiry"])

with chat_tab:
    st.markdown('<div class="section-heading">Chat with NovaTech</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Ask about deliveries, returns, warranties, payments and product support.</div>', unsafe_allow_html=True)
    st.markdown("**Popular questions**")
    cols = st.columns(2)
    for i, question in enumerate(FAQS):
        if cols[i % 2].button(question, key=f"faq_{i}", use_container_width=True):
            st.session_state.pending_question = question
    st.markdown("---")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    prompt = st.chat_input("Type your question for NovaTech...")
    if "pending_question" in st.session_state:
        prompt = st.session_state.pending_question
        del st.session_state.pending_question
    if prompt:
        st.session_state.messages.append({"role":"user","content":prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("NovaTech is preparing an answer..."):
                try:
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role":"system","content":COMPANY_INFO}, *st.session_state.messages],
                        temperature=0.2,
                    )
                    answer = response.choices[0].message.content or "I'm sorry, I couldn't prepare an answer. Please try again."
                except Exception as e:
                    print(f"OPENAI ERROR: {type(e).__name__}: {e}")
                    answer = "I'm sorry, I couldn't process your request right now. Please try again shortly."
                st.markdown(answer)
        st.session_state.messages.append({"role":"assistant","content":answer})

with inquiry_tab:
    st.markdown('<div class="section-heading">Contact customer support</div>', unsafe_allow_html=True)
    st.markdown('<div class="muted">Tell us what happened. Your inquiry will be recorded for the support team.</div>', unsafe_allow_html=True)
    with st.form("customer_inquiry_form", clear_on_submit=True):
        customer_name = st.text_input("Your name", placeholder="Enter your full name")
        customer_email = st.text_input("Email address", placeholder="you@example.com")
        category = st.selectbox("Inquiry category", CATEGORIES)
        issue = st.text_area("Describe your issue", placeholder="Please explain how we can help...", height=160)
        submitted = st.form_submit_button("Submit inquiry  →", use_container_width=True, type="primary")
        if submitted:
            if not customer_name.strip() or not customer_email.strip() or not issue.strip():
                st.error("Please complete your name, email, and issue description.")
            elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", customer_email.strip()):
                st.error("Please enter a valid email address.")
            else:
                submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                try:
                    file_exists = os.path.exists("inquiries.csv")
                    with open("inquiries.csv", "a", newline="", encoding="utf-8") as file:
                        writer = csv.writer(file)
                        if not file_exists or os.path.getsize("inquiries.csv") == 0:
                            writer.writerow(["Date","Name","Email","Category","Issue"])
                        writer.writerow([submitted_at, customer_name.strip(), customer_email.strip(), category, issue.strip()])
                except Exception as e:
                    print(f"INQUIRY SAVE ERROR: {type(e).__name__}: {e}")
                    st.error("We couldn't save your inquiry. Please try again.")
                else:
                    st.success("Your inquiry has been submitted successfully!")
                    st.info("Your inquiry has been recorded for the support team.")
                    try:
                        send_inquiry_email(
                            customer_name.strip(),
                            customer_email.strip(),
                            category,
                            issue.strip(),
                            submitted_at,
                        )
                        st.success("An email notification has been sent to NovaTech Support.")
                    except Exception as e:
                        print(f"EMAIL NOTIFICATION ERROR: {type(e).__name__}: {e}")
                        st.warning(
                            "Your inquiry was saved, but the email notification could not be sent. "
                            "The support team can still see it in the admin dashboard."
                        )
