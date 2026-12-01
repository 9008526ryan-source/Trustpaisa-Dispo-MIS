TrustPaisa Disposition CRM - deployment starter

Files:
- app.py: saved TrustPaisa CRM source code
- requirements.txt: Python dependencies

Run locally:
  python -m pip install -r requirements.txt
  streamlit run app.py

IMPORTANT:
This saved version uses a local SQLite file named trustpaisa_crm.db.
A new deployment will initialize a new empty database if no database file is supplied.
Streamlit Community Cloud local filesystem is not suitable for durable production data.
Do not use this deployment for live customer/payment records until persistent database storage,
backups, and appropriate access controls have been configured.

Initial login shown in the app source:
  username: admin
  password: Admin@123
Change this immediately before any use; do not expose this default credential.
