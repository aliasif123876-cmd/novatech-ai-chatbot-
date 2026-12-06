import streamlit as st
import pandas as pd
import os
import hashlib
import hmac

st.set_page_config(
    page_title="NovaTech Admin",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

INQUIRIES_FILE = "inquiries.csv"
UPDATES_FILE = "ticket_updates.csv"
NOTES_FILE = "ticket_notes.csv"
STATUSES = ["New", "In Progress", "Resolved"]
PRIORITIES = ["Low", "Medium", "High"]

# ---------------- VISUAL DESIGN ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#f5f7fb;color:#17233c;}
[data-testid="stHeader"] {background:rgba(245,247,251,.94);}
[data-testid="stSidebar"] {background:#101d36;border-right:1px solid #20304e;}
[data-testid="stSidebar"] * {color:#eef3ff !important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#cbd6eb !important;line-height:1.6;}
.hero {background:linear-gradient(120deg,#101d36 0%,#1b3764 65%,#245c9d 100%);padding:28px 32px;border-radius:21px;color:white;margin:4px 0 22px;box-shadow:0 12px 30px rgba(20,43,78,.12);}
.hero h1 {color:white !important;font-size:29px !important;font-weight:800 !important;margin:0 0 6px !important;letter-spacing:-.6px;}
.hero p {color:#d8e6fb !important;margin:0 !important;font-size:14px;}
.eyebrow {color:#8fc5ff;text-transform:uppercase;letter-spacing:1.5px;font-size:10px;font-weight:800;margin-bottom:8px;}
.section-title {font-size:20px;font-weight:800;color:#17233c;margin:5px 0;}
.section-subtitle {font-size:13px;color:#71809a;margin:0 0 14px;}
[data-testid="stMetric"] {background:white;border:1px solid #e5ebf4;border-radius:15px;padding:15px 17px;box-shadow:0 4px 14px rgba(22,42,74,.035);}
[data-testid="stMetricLabel"] {color:#71809a;font-weight:600;}
[data-testid="stMetricValue"] {color:#17233c;font-weight:800;}
div[data-testid="stTabs"] button {font-weight:700;color:#53627b;}
div[data-testid="stTabs"] button[aria-selected="true"] {color:#246fd0;}
div[data-testid="stExpander"] {background:white;border:1px solid #e5ebf4;border-radius:13px;overflow:hidden;}
.stButton > button,.stDownloadButton > button {border-radius:10px;font-weight:700;min-height:40px;border:1px solid #dce5f2;}
.stButton > button[kind="primary"] {background:#246fd0;border-color:#246fd0;color:white;}
.stTextInput input,.stSelectbox div[data-baseweb="select"],.stTextArea textarea {border-radius:10px;}
div[data-testid="stDataFrame"],div[data-testid="stDataEditor"] {border:1px solid #e5ebf4;border-radius:13px;overflow:hidden;}
.login-wrap {max-width:520px;margin:7vh auto 0;background:white;border:1px solid #e5ebf4;border-radius:20px;padding:30px;box-shadow:0 12px 35px rgba(22,42,74,.08);}
footer,#MainMenu {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ---------------- LOGIN ----------------
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if not st.session_state.admin_authenticated:
    st.markdown("""
    <div class="login-wrap">
      <div class="eyebrow" style="color:#246fd0">NOVATECH ELECTRONICS</div>
      <div style="font-size:27px;font-weight:800;color:#17233c;margin-bottom:5px">Admin sign in</div>
      <div style="font-size:13px;color:#71809a">Secure access to customer support operations</div>
    </div>
    """, unsafe_allow_html=True)
    with st.container():
        password = st.text_input("Admin password", type="password", placeholder="Enter your admin password")
        if st.button("Sign in  →", type="primary", use_container_width=True):
            correct_password = st.secrets["ADMIN_PASSWORD"]
            if hmac.compare_digest(password, correct_password):
                st.session_state.admin_authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password. Please try again.")
    st.stop()

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.markdown("""
    <div style="padding:12px 2px 20px">
      <div style="font-size:11px;letter-spacing:1.6px;color:#8fbfff;font-weight:800">NOVATECH ELECTRONICS</div>
      <div style="font-size:22px;font-weight:800;color:white;margin-top:5px">Admin Portal</div>
      <div style="font-size:12px;color:#aebed8;margin-top:4px">Customer support operations</div>
    </div>
    <div style="padding:12px;border:1px solid #2b3c5c;background:#182947;border-radius:12px;margin-bottom:12px">
      <div style="font-size:10px;color:#91a9cd;letter-spacing:1px;font-weight:700">WORKSPACE</div>
      <div style="font-size:13px;color:white;font-weight:700;margin-top:4px">Support management</div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Manage tickets, priorities, customer notes and reports.")
    if st.button("↪  Log out", use_container_width=True):
        st.session_state.admin_authenticated = False
        st.rerun()

# ---------------- LOAD DATA ----------------
st.markdown("""
<div class="hero">
  <div class="eyebrow">SUPPORT OPERATIONS · ADMINISTRATOR</div>
  <h1>Support dashboard</h1>
  <p>Review customer requests, manage ticket progress and keep your team organised.</p>
</div>
""", unsafe_allow_html=True)

if not os.path.exists(INQUIRIES_FILE):
    st.error("inquiries.csv not found. Make sure the admin app is running from your project folder.")
    st.stop()

try:
    df = pd.read_csv(INQUIRIES_FILE)
except Exception as exc:
    st.error(f"Could not read inquiries.csv: {exc}")
    st.stop()

required_columns = ["Date", "Name", "Email", "Category", "Issue"]
missing = [col for col in required_columns if col not in df.columns]
if missing:
    st.error("The inquiry file is missing expected columns: " + ", ".join(missing))
    st.stop()

if df.empty:
    st.info("No customer inquiries yet.")
    st.stop()

# Stable ticket ID derived from the submitted inquiry fields.
def make_id(row):
    raw = "|".join(str(row.get(col, "")) for col in required_columns)
    return hashlib.md5(raw.encode("utf-8")).hexdigest()

df["Ticket_ID"] = df.apply(make_id, axis=1)

# Restore previously saved status and priority values.
if os.path.exists(UPDATES_FILE):
    try:
        updates = pd.read_csv(UPDATES_FILE)
    except Exception:
        updates = pd.DataFrame(columns=["Ticket_ID", "Status", "Priority"])
else:
    updates = pd.DataFrame(columns=["Ticket_ID", "Status", "Priority"])

if not {"Ticket_ID", "Status", "Priority"}.issubset(updates.columns):
    updates = pd.DataFrame(columns=["Ticket_ID", "Status", "Priority"])

updates = updates.drop_duplicates("Ticket_ID", keep="last")
df = df.merge(updates, on="Ticket_ID", how="left")
df["Status"] = df["Status"].fillna("New")
df["Priority"] = df["Priority"].fillna("Medium")

# ---------------- METRICS ----------------
total = len(df)
new_count = int((df["Status"] == "New").sum())
progress_count = int((df["Status"] == "In Progress").sum())
resolved_count = int((df["Status"] == "Resolved").sum())
high_count = int((df["Priority"] == "High").sum())

st.markdown('<div class="section-title">At a glance</div><div class="section-subtitle">Current customer support workload</div>', unsafe_allow_html=True)
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Total inquiries", total)
m2.metric("New", new_count)
m3.metric("In progress", progress_count)
m4.metric("Resolved", resolved_count)
m5.metric("High priority", high_count)

# ---------------- TABS ----------------
tickets_tab, insights_tab, notes_tab = st.tabs(["🎫  Ticket management", "📈  Insights & export", "📝  Internal notes"])

with tickets_tab:
    st.markdown('<div class="section-title">Customer tickets</div><div class="section-subtitle">Search, filter and update customer requests.</div>', unsafe_allow_html=True)
    f1, f2, f3 = st.columns([1, 1, 2])
    with f1:
        status_filter = st.selectbox("Status", ["All"] + STATUSES)
    with f2:
        priority_filter = st.selectbox("Priority", ["All"] + PRIORITIES)
    with f3:
        search = st.text_input("Search tickets", placeholder="Search name, email, category or issue")

    view = df.copy()
    if status_filter != "All":
        view = view[view["Status"] == status_filter]
    if priority_filter != "All":
        view = view[view["Priority"] == priority_filter]
    if search:
        mask = view.astype(str).apply(
            lambda row: row.str.contains(search, case=False, na=False).any(),
            axis=1,
        )
        view = view[mask]

    st.caption(f"Showing {len(view)} of {total} tickets")
    display_columns = ["Date", "Name", "Email", "Category", "Issue", "Status", "Priority"]
    edited = st.data_editor(
        view[display_columns],
        use_container_width=True,
        hide_index=True,
        disabled=["Date", "Name", "Email", "Category", "Issue"],
        column_config={
            "Date": st.column_config.TextColumn("Submitted", width="medium"),
            "Name": st.column_config.TextColumn("Customer", width="medium"),
            "Email": st.column_config.TextColumn("Email", width="medium"),
            "Category": st.column_config.TextColumn("Category", width="medium"),
            "Issue": st.column_config.TextColumn("Customer issue", width="large"),
            "Status": st.column_config.SelectboxColumn("Status", options=STATUSES, required=True),
            "Priority": st.column_config.SelectboxColumn("Priority", options=PRIORITIES, required=True),
        },
        key="ticket_editor_redesigned",
    )

    if st.button("💾  Save ticket changes", type="primary"):
        for idx in edited.index:
            if idx in df.index:
                df.loc[idx, "Status"] = edited.loc[idx, "Status"]
                df.loc[idx, "Priority"] = edited.loc[idx, "Priority"]
        df[["Ticket_ID", "Status", "Priority"]].drop_duplicates("Ticket_ID").to_csv(UPDATES_FILE, index=False)
        st.success("Ticket updates saved successfully.")
        st.rerun()

with insights_tab:
    st.markdown('<div class="section-title">Inquiry insights</div><div class="section-subtitle">A quick breakdown of customer requests.</div>', unsafe_allow_html=True)
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("**Inquiries by category**")
        if not df["Category"].dropna().empty:
            st.bar_chart(df["Category"].value_counts())
        else:
            st.info("No category data available.")
    with right:
        st.markdown("**Ticket status breakdown**")
        status_counts = df["Status"].value_counts().reindex(STATUSES, fill_value=0)
        st.bar_chart(status_counts)
        st.markdown("**Priority breakdown**")
        priority_counts = df["Priority"].value_counts().reindex(PRIORITIES, fill_value=0)
        st.bar_chart(priority_counts)

    export_df = df.drop(columns=["Ticket_ID"], errors="ignore")
    st.download_button(
        label="📥  Download all inquiries (CSV)",
        data=export_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="novatech_customer_inquiries.csv",
        mime="text/csv",
        use_container_width=True,
    )

with notes_tab:
    st.markdown('<div class="section-title">Internal ticket notes</div><div class="section-subtitle">Private notes for your support team. These are not shown to customers.</div>', unsafe_allow_html=True)
    if os.path.exists(NOTES_FILE):
        try:
            notes_df = pd.read_csv(NOTES_FILE)
        except Exception:
            notes_df = pd.DataFrame(columns=["Ticket_ID", "Internal Notes"])
    else:
        notes_df = pd.DataFrame(columns=["Ticket_ID", "Internal Notes"])

    if not {"Ticket_ID", "Internal Notes"}.issubset(notes_df.columns):
        notes_df = pd.DataFrame(columns=["Ticket_ID", "Internal Notes"])
    notes_map = dict(zip(notes_df["Ticket_ID"], notes_df["Internal Notes"]))

    for _, row in df.iterrows():
        ticket_id = row["Ticket_ID"]
        customer = row.get("Name", "Customer")
        with st.expander(f"🎫 {customer} · {str(row.get('Category', 'Inquiry'))} · {str(row.get('Date', ''))}"):
            st.write(f"**Issue:** {row.get('Issue', 'N/A')}")
            current_note = notes_map.get(ticket_id, "")
            if pd.isna(current_note):
                current_note = ""
            st.text_area(
                "Internal staff notes",
                value=str(current_note),
                height=110,
                key=f"note_redesigned_{ticket_id}",
            )

    if st.button("💾  Save all notes", type="primary"):
        updated_notes = []
        for _, row in df.iterrows():
            ticket_id = row["Ticket_ID"]
            updated_notes.append({
                "Ticket_ID": ticket_id,
                "Internal Notes": st.session_state.get(f"note_redesigned_{ticket_id}", ""),
            })
        pd.DataFrame(updated_notes).to_csv(NOTES_FILE, index=False)
        st.success("Internal notes saved successfully.")
        st.rerun()

st.markdown("---")
st.caption("NovaTech Electronics · Internal support dashboard")
