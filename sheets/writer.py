"""
sheets/writer.py
Appends inbound deal submissions to the Deal-Submissions tab.
"""

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SHEET_NAME = "webhook-deal"
TAB_NAME   = "Deal-Submissions"

HEADERS = [
    "Timestamp", "Company Name", "Stage", "Sector", "Founded Year",
    "Team Size", "Monthly Revenue", "Monthly Burn", "Cash on Hand",
    "TAM (billions)", "Prior Funding", "Notable Investors", "Website",
    "Pitch Deck Path", "Description", "YC Batch",
    "Founder Name", "Founder Email"
]


def get_client():
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    return gspread.authorize(creds)


def ensure_tab(sh):
    try:
        ws = sh.worksheet(TAB_NAME)
    except gspread.exceptions.WorksheetNotFound:
        ws = sh.add_worksheet(title=TAB_NAME, rows=1000, cols=len(HEADERS))
        ws.update([HEADERS], "A1")
        ws.format("A1:R1", {"textFormat": {"bold": True}})
    return ws


def append_deal(deal: dict) -> int:
    """
    Appends one deal to the sheet. Returns the row number written.
    """
    gc = get_client()
    sh = gc.open(SHEET_NAME)
    ws = ensure_tab(sh)

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    row = [
        ts,
        deal.get("company",       ""),
        deal.get("stage",         ""),
        deal.get("sector",        ""),
        deal.get("founded",       ""),
        deal.get("team_size",     ""),
        deal.get("mrr",           ""),
        deal.get("burn",          ""),
        deal.get("cash",          ""),
        deal.get("tam",           ""),
        deal.get("prior_funding", ""),
        deal.get("investors",     ""),
        deal.get("website",       ""),
        deal.get("pitch_deck",    ""),
        deal.get("summary",       ""),
        deal.get("yc_batch",      ""),
        deal.get("founder_name",  ""),
        deal.get("founder_email", ""),
    ]

    ws.append_row(row, value_input_option="USER_ENTERED")

    # Return the row number of the appended row
    all_rows = ws.get_all_values()
    return len(all_rows)
