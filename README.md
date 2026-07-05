# 🏦 Banking Management System

A **Banking Account Management System** built with **Python**, **PostgreSQL**, and a **Streamlit** web dashboard (plus a command-line interface). Supports account creation, secure PIN-based login, deposits, withdrawals, fund transfers, transaction history, and an admin panel with analytics.

## ✨ Features

- **Account Management** — Create account, login with account number + PIN, update info, close account
- **Transactions** — Deposit, Withdraw, Transfer funds between accounts
- **Security**
  - PINs are hashed with SHA-256 (never stored in plain text)
  - Brute-force login lockout after repeated failed attempts
  - Admin panel protected by a separate password (via environment variable)
- **Audit Logging** — Every action (login, deposit, withdrawal, transfer, etc.) is logged with a timestamp
- **Analytics** — Total accounts, total balance held, transaction charts (via Plotly)
- **Two interfaces**:
  - `app.py` — Streamlit web dashboard (modern dark-themed UI, charts, admin mode)
  - `main.py` — Command-line (terminal) menu-driven interface

## 🛠️ Tech Stack

- **Python 3**
- **PostgreSQL** (database)
- **psycopg2** (PostgreSQL driver)
- **Streamlit**, **streamlit-option-menu**, **streamlit-extras** (web UI)
- **Plotly**, **Pandas** (analytics/visuals)
- **python-dotenv** (environment variable management)

## 📂 Project Structure

```
BANKING_MANAGEMENT_SYSTEM/
├── app.py              # Streamlit web application (dashboard, transfers, admin panel)
├── main.py             # CLI entry point (basic version)
├── main1.py            # Core banking logic (BankSystem, Account, Audit classes)
│                        #   — includes extra security (login lockout, transfers)
│                        #   used by app.py
├── database.py          # Database connection setup
├── requirements.txt     # Python dependencies
├── .env.example          # Sample environment variable file
├── .gitignore
└── README.md
```

> **Note:** `main.py` and `main1.py` both contain the core `BankSystem` logic — `main1.py` is the more complete/secure version (adds transfer support and brute-force login protection) and is what `app.py` actually imports. `main.py` is kept as the original standalone CLI version. You can safely use either CLI (`python main.py`) or the web app (`streamlit run app.py`).

## ⚙️ Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/BANKING_MANAGEMENT_SYSTEM.git
cd BANKING_MANAGEMENT_SYSTEM
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL
Make sure PostgreSQL is installed and running, and create a database (e.g. `banksystemmanagement`).

### 5. Configure environment variables
Copy `.env.example` to `.env` and fill in your actual credentials:
```bash
cp .env.example .env
```
Then edit `.env`:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=banksystemmanagement
DB_USER=postgres
DB_PASSWORD=your_password_here
ADMIN_PASSWORD=change_this_admin_password
```

> ⚠️ **Never commit your real `.env` file to GitHub.** It's already excluded via `.gitignore`.

### 6. Run the application

**Web app (Streamlit):**
```bash
streamlit run app.py
```

**CLI app:**
```bash
python main.py
```

## 🗄️ Database Schema

- **accounts** — account_number (PK), name, pin (hashed), balance, created_at
- **audit** — id, account_number (FK), holder_name, action, amount, timestamp

Tables are auto-created on first run if they don't already exist.

## 📌 Notes / Future Improvements

- Consolidate `main.py` and `main1.py` into a single core module to avoid duplicated logic.
- Add unit tests for account operations and transfers.
- Add rate limiting / captcha on the admin login as an extra layer of protection.

## 📄 License

This project is open source and available for personal/educational use.
