"""
sheets/reader.py
Reads all deal submissions from the Google Sheet.
Used by the /deals admin endpoint.
"""

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SHEET_NAME = "webhook-deal"
TAB_NAME   = "Deal-Submissions"


def get_client():
    creds = Credentials.from_service_account_file("credentials.json", scopes=SCOPES)
    return gspread.authorize(creds)


def get_all_deals() -> list:
    gc = get_client()
    sh = gc.open(SHEET_NAME)

    try:
        ws = sh.worksheet(TAB_NAME)
    except gspread.exceptions.WorksheetNotFound:
        return []

    return ws.get_all_records()
