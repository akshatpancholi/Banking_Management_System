"""
Banking System Management — Streamlit GUI
Wraps the BankSystem / Account / Audit logic from main1.py.
Includes: transfers, analytics, CSV export, and an admin panel.
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv

from main1 import BankSystem
from database import connect_to_database

load_dotenv()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# ----------------------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="Banking System Management",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------
# STYLE — minimal, modern, card based
# ----------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    :root{
        --bg: #0f1117;
        --panel: #161923;
        --panel-alt: #1c2030;
        --border: #262b3a;
        --text: #eef0f6;
        --muted: #8a90a6;
        --accent: #6c5ce7;
        --accent2: #00d9a3;
        --danger: #ff5c7c;
    }

    .stApp { background: var(--bg); }
    #MainMenu, footer, header { visibility: hidden; }

    section[data-testid="stSidebar"] {
        background: var(--panel);
        border-right: 1px solid var(--border);
    }

    h1, h2, h3, h4, p, span, label, div { color: var(--text); }

    .brand {
        display:flex; align-items:center; gap:10px;
        padding: 6px 0 22px 0;
        border-bottom: 1px solid var(--border);
        margin-bottom: 20px;
    }
    .brand-badge{
        width:38px; height:38px; border-radius:11px;
        background: linear-gradient(135deg, var(--accent), #a78bfa);
        display:flex; align-items:center; justify-content:center;
        font-size:20px;
    }
    .brand-title{ font-weight:800; font-size:20px; letter-spacing:-0.5px; }
    .brand-sub{ font-size:11px; color: var(--muted); margin-top:-4px; }

    .card{
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 18px;
    }

    .balance-card{
        background: linear-gradient(135deg, #6c5ce7 0%, #4834d4 100%);
        border-radius: 20px;
        padding: 28px 30px;
        color: white;
        margin-bottom: 22px;
        box-shadow: 0 12px 30px -12px rgba(108,92,231,0.55);
    }
    .balance-label{ font-size: 13px; opacity:0.85; text-transform:uppercase; letter-spacing:1px; }
    .balance-amount{ font-size: 42px; font-weight: 800; margin-top:4px; letter-spacing:-1px; }
    .balance-meta{ font-size:12.5px; opacity:0.85; margin-top:10px; }

    .stat-pill{
        display:inline-block; background: var(--panel-alt);
        border:1px solid var(--border); border-radius:10px;
        padding: 4px 10px; font-size: 12px; color: var(--muted);
        margin-right: 8px;
    }

    .admin-pill{
        display:inline-block; background: rgba(255,92,124,0.12);
        border:1px solid var(--danger); color: var(--danger);
        border-radius:10px; padding: 3px 10px; font-size: 11.5px;
        font-weight:700; letter-spacing: 0.5px;
    }

    .section-title{ font-weight:700; font-size:15px; margin-bottom:14px; display:flex; align-items:center; gap:8px; }

    .stButton>button{
        border-radius: 10px; border: 1px solid var(--border);
        background: var(--accent); color: white; font-weight:600;
        padding: 8px 18px; transition: all 0.15s ease;
    }
    .stButton>button:hover{ background: #5b4bd6; border-color:#5b4bd6; transform: translateY(-1px); }

    div[data-testid="stForm"]{
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 22px 24px 6px 24px;
    }

    .stTextInput>div>div>input, .stNumberInput>div>div>input{
        background: var(--panel-alt) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        color: var(--text) !important;
    }

    .stDataFrame{ border-radius: 12px; overflow:hidden; }

    .badge-in{ color: var(--accent2); font-weight:600; }
    .badge-out{ color: var(--danger); font-weight:600; }

    .empty-state{ text-align:center; padding: 40px 20px; color: var(--muted); }

    /* Safety net: force native Streamlit components to respect the dark theme
       even on platforms that ignore .streamlit/config.toml */
    div[data-testid="stAlertContainer"],
    div[data-testid="stNotification"],
    .stAlert{
        background: var(--panel-alt) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        color: var(--text) !important;
    }
    div[data-testid="stAlertContainer"] p,
    div[data-testid="stNotification"] p,
    .stAlert p{ color: var(--text) !important; }

    div[data-testid="stCodeBlock"], pre, code{
        background: #0b0d13 !important;
        color: var(--accent2) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
    }

    div[data-testid="stExpander"]{
        background: var(--panel) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
    }

    div[data-testid="stMetric"]{
        background: var(--panel) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 10px 14px !important;
    }

    .stSelectbox > div > div, .stCheckbox{ color: var(--text) !important; }
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# BANK SYSTEM SINGLETON
# ----------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_bank():
    return BankSystem()


bank = get_bank()

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#eef0f6", family="Inter"),
    margin=dict(l=10, r=10, t=40, b=10),
)

# ----------------------------------------------------------------------
# SESSION STATE
# ----------------------------------------------------------------------
defaults = {
    "account": None,
    "pin": None,
    "is_admin": False,
    "flash": None,
    "new_account": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def flash(kind, msg):
    st.session_state.flash = (kind, msg)


def show_flash():
    if st.session_state.flash:
        kind, msg = st.session_state.flash
        getattr(st, kind)(msg)
        st.session_state.flash = None


def logout():
    st.session_state.account = None
    st.session_state.pin = None
    st.session_state.is_admin = False


# ----------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
        <div class="brand">
            <div class="brand-badge">🏦</div>
            <div>
                <div class="brand-title">Banking System Management</div>
                <div class="brand-sub">Secure account management</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    nav = None

    if st.session_state.is_admin:
        st.markdown("<span class='admin-pill'>ADMIN MODE</span>", unsafe_allow_html=True)
        st.markdown("---")
        nav = st.radio(
            "Navigate",
            ["Overview", "All Accounts", "All Audit Logs"],
            label_visibility="collapsed",
        )
        st.markdown("---")
        if st.button("Exit Admin Mode", use_container_width=True):
            logout()
            st.rerun()

    elif st.session_state.account:
        acc = st.session_state.account
        st.markdown(f"**{acc.get_name()}**")
        st.markdown(f"<span class='stat-pill'>#{acc.get_account_number()}</span>", unsafe_allow_html=True)
        st.markdown("---")
        nav = st.radio(
            "Navigate",
            ["Dashboard", "Deposit", "Withdraw", "Transfer", "History", "Account Settings", "Close Account"],
            label_visibility="collapsed",
        )
        st.markdown("---")
        if st.button("Log out", use_container_width=True):
            logout()
            st.rerun()

    else:
        with st.expander("🛡️  Admin Login"):
            admin_pw = st.text_input("Admin password", type="password", key="admin_pw_input")
            if st.button("Enter Admin Mode", use_container_width=True):
                if admin_pw == ADMIN_PASSWORD:
                    st.session_state.is_admin = True
                    st.rerun()
                else:
                    st.error("Incorrect admin password.")


# ========================================================================
# ADMIN VIEWS
# ========================================================================
if st.session_state.is_admin:
    accounts = bank.get_all_accounts_summary() or []
    all_logs = bank.get_all_audit_logs() or []

    if nav == "Overview":
        st.markdown("<h2>Admin Overview</h2>", unsafe_allow_html=True)

        total_balance = sum(a["balance"] for a in accounts)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f"""<div class="card"><div class="section-title">👥 Total Accounts</div>
                <h3 style="margin:0;">{len(accounts)}</h3></div>""", unsafe_allow_html=True)
        with col2:
            st.markdown(f"""<div class="card"><div class="section-title">💰 Total Balance Held</div>
                <h3 style="margin:0;">₹ {total_balance:,.2f}</h3></div>""", unsafe_allow_html=True)
        with col3:
            st.markdown(f"""<div class="card"><div class="section-title">🧾 Total Transactions</div>
                <h3 style="margin:0;">{len(all_logs)}</h3></div>""", unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("<div class='section-title'>Balance Distribution (Top 10)</div>", unsafe_allow_html=True)
            if accounts:
                top = sorted(accounts, key=lambda a: a["balance"], reverse=True)[:10]
                df = pd.DataFrame(top)
                fig = px.bar(df, x="name", y="balance", labels={"name": "Account Holder", "balance": "Balance (₹)"})
                fig.update_layout(**PLOTLY_LAYOUT)
                fig.update_traces(marker_color="#6c5ce7")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.markdown("<div class='empty-state'>No accounts yet.</div>", unsafe_allow_html=True)

        with c2:
            st.markdown("<div class='section-title'>Transaction Type Breakdown</div>", unsafe_allow_html=True)
            if all_logs:
                action_counts = pd.DataFrame(all_logs)["action"].value_counts().reset_index()
                action_counts.columns = ["Action", "Count"]
                fig = px.pie(action_counts, names="Action", values="Count", hole=0.55,
                             color_discrete_sequence=px.colors.sequential.Purples_r)
                fig.update_layout(**PLOTLY_LAYOUT)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.markdown("<div class='empty-state'>No activity yet.</div>", unsafe_allow_html=True)

    elif nav == "All Accounts":
        st.markdown("<h2>All Accounts</h2>", unsafe_allow_html=True)
        search = st.text_input("🔍 Search by name or account number")

        if accounts:
            df = pd.DataFrame(accounts)
            if search:
                mask = (
                    df["name"].str.contains(search, case=False, na=False)
                    | df["account_number"].str.contains(search, case=False, na=False)
                )
                df = df[mask]
            df_display = df.rename(columns={
                "account_number": "Account Number", "name": "Name",
                "balance": "Balance (₹)", "created_at": "Created At",
            })
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Export as CSV",
                df_display.to_csv(index=False).encode("utf-8"),
                "accounts.csv", "text/csv", use_container_width=True,
            )
        else:
            st.markdown("<div class='empty-state'>No accounts found.</div>", unsafe_allow_html=True)

    elif nav == "All Audit Logs":
        st.markdown("<h2>All Audit Logs</h2>", unsafe_allow_html=True)
        if all_logs:
            df = pd.DataFrame(all_logs)
            actions = ["All"] + sorted(df["action"].unique().tolist())
            chosen = st.selectbox("Filter by action", actions)
            if chosen != "All":
                df = df[df["action"] == chosen]
            df_display = df.rename(columns={
                "timestamp": "Timestamp", "holder_name": "Holder",
                "action": "Action", "amount": "Amount (₹)",
            })[["Timestamp", "Holder", "Action", "Amount (₹)"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Export as CSV",
                df_display.to_csv(index=False).encode("utf-8"),
                "audit_logs.csv", "text/csv", use_container_width=True,
            )
        else:
            st.markdown("<div class='empty-state'>No audit logs found.</div>", unsafe_allow_html=True)

    st.stop()


# ========================================================================
# AUTH VIEW (not logged in, not admin)
# ========================================================================
if not st.session_state.account:
    st.markdown("<h1 style='margin-bottom:4px;'>Welcome to Banking System Management</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color:#8a90a6; margin-top:0;'>Open an account or log in to manage your money.</p>", unsafe_allow_html=True)

    tab_login, tab_create = st.tabs(["🔐  Log In", "✨  New Account"])

    with tab_login:
        show_flash()
        with st.form("login_form"):
            st.markdown("<div class='section-title'>Log in to your account</div>", unsafe_allow_html=True)
            account_number = st.text_input("Account number", placeholder="e.g. AB12CD34EF")
            pin = st.text_input("4-digit PIN", type="password", max_chars=4, placeholder="••••")
            submitted = st.form_submit_button("Log In", use_container_width=True)

            if submitted:
                if not account_number or not pin:
                    st.error("Please enter both account number and PIN.")
                else:
                    with st.spinner("Verifying credentials..."):
                        account, message = bank.login(account_number.strip(), pin.strip())
                    if account:
                        st.session_state.account = account
                        st.session_state.pin = pin.strip()
                        flash("success", f"Welcome back, {account.get_name()}!")
                        st.toast(f"Logged in as {account.get_name()}", icon="✅")
                        st.rerun()
                    else:
                        st.error(message)

    with tab_create:
        if st.session_state.new_account:
            info = st.session_state.new_account
            st.success(f"Account created successfully for **{info['name']}**! Save these details securely:")
            st.code(f"Account Number: {info['number']}\nPIN: {info['pin']}")
            st.warning("This PIN will not be shown again. Store it somewhere safe.")
            if st.button("Got it, dismiss", key="dismiss_new_account"):
                st.session_state.new_account = None
                st.rerun()
            st.markdown("---")

        with st.form("create_form"):
            st.markdown("<div class='section-title'>Create a new account</div>", unsafe_allow_html=True)
            name = st.text_input("Full name", placeholder="Jane Doe")
            c1, c2 = st.columns(2)
            with c1:
                new_pin = st.text_input("4-digit PIN", type="password", max_chars=4)
            with c2:
                confirm_pin = st.text_input("Confirm PIN", type="password", max_chars=4)
            submitted = st.form_submit_button("Create Account", use_container_width=True)

            if submitted:
                if not name.strip():
                    st.error("Name cannot be empty.")
                elif len(new_pin) != 4 or not new_pin.isdigit():
                    st.error("PIN must be exactly 4 digits.")
                elif new_pin != confirm_pin:
                    st.error("PINs do not match.")
                else:
                    with st.spinner("Creating your account..."):
                        account = bank.create_account(name.strip(), new_pin)
                    if account:
                        st.toast("Account created!", icon="🎉")
                        st.session_state.new_account = {
                            "number": account.get_account_number(),
                            "pin": new_pin,
                            "name": account.get_name(),
                        }
                        st.rerun()
                    else:
                        test_conn = connect_to_database()
                        if test_conn is None:
                            st.error(
                                "❌ Could not connect to the database. Check that PostgreSQL is "
                                "running and that DB_HOST / DB_NAME / DB_USER / DB_PASSWORD in "
                                "your .env file are correct."
                            )
                        else:
                            test_conn.close()
                            st.error("Could not create account (a database error occurred while saving). Please try again.")

    st.stop()


# ========================================================================
# LOGGED-IN USER VIEWS
# ========================================================================
account = st.session_state.account
pin = st.session_state.pin
show_flash()

balance = bank.get_account_balance(account.get_account_number(), pin)
if balance is None:
    st.error("Session expired or invalid. Please log in again.")
    logout()
    st.rerun()

# ---------------- DASHBOARD ----------------
if nav == "Dashboard":
    st.markdown(f"<h2>Hi, {account.get_name()} 👋</h2>", unsafe_allow_html=True)

    st.markdown(f"""
        <div class="balance-card">
            <div class="balance-label">Available Balance</div>
            <div class="balance-amount">₹ {balance:,.2f}</div>
            <div class="balance-meta">Account #{account.get_account_number()}</div>
        </div>
    """, unsafe_allow_html=True)

    logs = bank.get_single_audit_logs(account.get_account_number()) or []
    deposits = sum(l["amount"] for l in logs if l["action"] in ("Amount Deposited", "Transfer Received"))
    withdrawals = sum(l["amount"] for l in logs if l["action"] in ("Amount Withdrawn", "Transfer Sent"))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""<div class="card"><div class="section-title">💰 Total In</div>
            <h3 style="margin:0;">₹ {deposits:,.2f}</h3></div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class="card"><div class="section-title">📤 Total Out</div>
            <h3 style="margin:0;">₹ {withdrawals:,.2f}</h3></div>""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""<div class="card"><div class="section-title">🧾 Transactions</div>
            <h3 style="margin:0;">{len(logs)}</h3></div>""", unsafe_allow_html=True)

    if logs:
        st.markdown("<div class='section-title'>Balance Trend</div>", unsafe_allow_html=True)
        df = pd.DataFrame(logs).sort_values("timestamp")

        def signed(row):
            if row["action"] in ("Amount Deposited", "Transfer Received"):
                return row["amount"]
            if row["action"] in ("Amount Withdrawn", "Transfer Sent"):
                return -row["amount"]
            return 0.0

        df["delta"] = df.apply(signed, axis=1)
        df["running_balance"] = df["delta"].cumsum()
        fig = px.line(df, x="timestamp", y="running_balance", markers=True,
                      labels={"timestamp": "Time", "running_balance": "Balance (₹)"})
        fig.update_layout(**PLOTLY_LAYOUT)
        fig.update_traces(line_color="#00d9a3")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<div class='section-title'>Recent Activity</div>", unsafe_allow_html=True)
    if logs:
        for log in logs[:5]:
            is_credit = log["action"] in ("Amount Deposited", "Account Created", "Transfer Received")
            is_debit = log["action"] in ("Amount Withdrawn", "Transfer Sent")
            sign = "+" if is_credit else ("-" if is_debit else "")
            cls = "badge-in" if is_credit else ("badge-out" if is_debit else "")
            st.markdown(f"""
                <div class="card" style="padding:14px 20px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <div style="font-weight:600;">{log['action']}</div>
                        <div style="font-size:12px; color:#8a90a6;">{log['timestamp']}</div>
                    </div>
                    <div class="{cls}" style="font-size:16px;">{sign} ₹{log['amount']:,.2f}</div>
                </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("<div class='empty-state'>No transactions yet.</div>", unsafe_allow_html=True)


# ---------------- DEPOSIT ----------------
elif nav == "Deposit":
    st.markdown("<h2>Deposit Money</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#8a90a6;'>Current balance: <strong>₹ {balance:,.2f}</strong></p>", unsafe_allow_html=True)

    with st.form("deposit_form"):
        amount = st.number_input("Amount to deposit (₹)", min_value=0.0, step=100.0, format="%.2f")
        submitted = st.form_submit_button("Deposit", use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("Enter an amount greater than zero.")
            else:
                with st.spinner("Processing deposit..."):
                    ok = bank.deposit(account.get_account_number(), pin, amount)
                if ok:
                    st.toast(f"₹{amount:,.2f} deposited", icon="💰")
                    flash("success", f"₹{amount:,.2f} deposited successfully!")
                    st.rerun()
                else:
                    st.error("Deposit failed. Please try again.")


# ---------------- WITHDRAW ----------------
elif nav == "Withdraw":
    st.markdown("<h2>Withdraw Money</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#8a90a6;'>Current balance: <strong>₹ {balance:,.2f}</strong></p>", unsafe_allow_html=True)

    with st.form("withdraw_form"):
        amount = st.number_input("Amount to withdraw (₹)", min_value=0.0, step=100.0, format="%.2f")
        submitted = st.form_submit_button("Withdraw", use_container_width=True)
        if submitted:
            if amount <= 0:
                st.error("Enter an amount greater than zero.")
            elif amount > balance:
                st.error("Insufficient balance.")
            else:
                with st.spinner("Processing withdrawal..."):
                    ok = bank.withdraw(account.get_account_number(), pin, amount)
                if ok:
                    st.toast(f"₹{amount:,.2f} withdrawn", icon="📤")
                    flash("success", f"₹{amount:,.2f} withdrawn successfully!")
                    st.rerun()
                else:
                    st.error("Withdrawal failed. Please try again.")


# ---------------- TRANSFER ----------------
elif nav == "Transfer":
    st.markdown("<h2>Transfer Money</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#8a90a6;'>Current balance: <strong>₹ {balance:,.2f}</strong></p>", unsafe_allow_html=True)

    with st.form("transfer_form"):
        to_account = st.text_input("Recipient account number")
        amount = st.number_input("Amount to transfer (₹)", min_value=0.0, step=100.0, format="%.2f")
        submitted = st.form_submit_button("Transfer", use_container_width=True)
        if submitted:
            if not to_account.strip():
                st.error("Enter a recipient account number.")
            elif amount <= 0:
                st.error("Enter an amount greater than zero.")
            elif amount > balance:
                st.error("Insufficient balance.")
            else:
                with st.spinner("Processing transfer..."):
                    success, message = bank.transfer(
                        account.get_account_number(), pin, to_account.strip(), amount
                    )
                if success:
                    st.toast("Transfer complete", icon="💸")
                    flash("success", message)
                    st.rerun()
                else:
                    st.error(message)


# ---------------- HISTORY ----------------
elif nav == "History":
    st.markdown("<h2>Transaction History</h2>", unsafe_allow_html=True)
    logs = bank.get_single_audit_logs(account.get_account_number()) or []

    if logs:
        df = pd.DataFrame(logs)[["timestamp", "action", "amount", "holder_name"]]
        df.columns = ["Timestamp", "Action", "Amount (₹)", "By"]
        st.dataframe(
            df.assign(**{"Amount (₹)": df["Amount (₹)"].map(lambda x: f"{x:,.2f}")}),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "⬇️ Export as CSV",
            df.to_csv(index=False).encode("utf-8"),
            f"transactions_{account.get_account_number()}.csv",
            "text/csv", use_container_width=True,
        )
    else:
        st.markdown("<div class='empty-state'>No transaction history found.</div>", unsafe_allow_html=True)


# ---------------- ACCOUNT SETTINGS ----------------
elif nav == "Account Settings":
    st.markdown("<h2>Account Settings</h2>", unsafe_allow_html=True)

    t1, t2 = st.tabs(["👤  Update Name", "🔑  Change PIN"])

    with t1:
        with st.form("update_name_form"):
            st.markdown("<div class='section-title'>Update your name</div>", unsafe_allow_html=True)
            new_name = st.text_input("Full name", value=account.get_name())
            submitted = st.form_submit_button("Save Changes", use_container_width=True)
            if submitted:
                if not new_name.strip():
                    st.error("Name cannot be empty.")
                else:
                    account.set_name(new_name.strip())
                    if bank.update_account(account):
                        st.session_state.account = account
                        flash("success", "Name updated successfully.")
                        st.rerun()
                    else:
                        st.error("Could not update name. Please try again.")

    with t2:
        with st.form("change_pin_form"):
            st.markdown("<div class='section-title'>Change your PIN</div>", unsafe_allow_html=True)
            old_pin = st.text_input("Current PIN", type="password", max_chars=4)
            c1, c2 = st.columns(2)
            with c1:
                new_pin = st.text_input("New 4-digit PIN", type="password", max_chars=4)
            with c2:
                confirm_pin = st.text_input("Confirm new PIN", type="password", max_chars=4)
            submitted = st.form_submit_button("Update PIN (logs you out)", use_container_width=True)

            if submitted:
                if old_pin.strip() != pin:
                    st.error("Current PIN is incorrect.")
                elif len(new_pin) != 4 or not new_pin.isdigit():
                    st.error("New PIN must be exactly 4 digits.")
                elif new_pin != confirm_pin:
                    st.error("New PINs do not match.")
                else:
                    account.set_pin_hash(new_pin)
                    if bank.update_account(account):
                        logout()
                        flash("success", "PIN updated. Please log in again with your new PIN.")
                        st.rerun()
                    else:
                        st.error("Could not update PIN. Please try again.")


# ---------------- CLOSE ACCOUNT ----------------
elif nav == "Close Account":
    st.markdown("<h2>Close Account</h2>", unsafe_allow_html=True)
    st.markdown("""
        <div class="card" style="border-color:#ff5c7c;">
            <p style="margin:0; color:#ff9fb1;">⚠️ This action is permanent. Closing your account will
            delete your balance and all transaction history. This cannot be undone.</p>
        </div>
    """, unsafe_allow_html=True)

    with st.form("close_account_form"):
        confirm_pin = st.text_input("Re-enter your PIN to confirm", type="password", max_chars=4)
        confirm_check = st.checkbox("I understand this action is permanent.")
        submitted = st.form_submit_button("Permanently Close Account", use_container_width=True)

        if submitted:
            if confirm_pin.strip() != pin:
                st.error("PIN does not match.")
            elif not confirm_check:
                st.error("Please confirm you understand this action is permanent.")
            else:
                if bank.delete_account(account.get_account_number(), pin):
                    logout()
                    flash("success", "Account closed successfully. Goodbye!")
                    st.rerun()
                else:
                    st.error("Could not close account. Please try again.")