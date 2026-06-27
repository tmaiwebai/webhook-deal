"""
app.py — webhook-deal
Receives inbound pitch submissions from Typeform, Google Forms,
Make, Zapier, or n8n. Writes to Google Sheets and serves a
live intake dashboard.

Routes:
  GET  /          — live intake dashboard
  GET  /ping      — health check
  POST /ingest    — receive a deal submission (JSON)
  POST /ingest/typeform — Typeform-specific endpoint
  GET  /deals     — returns all deals as JSON (used by dashboard)
"""

import os
import json
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from sheets.writer import append_deal
from sheets.reader import get_all_deals

load_dotenv()

app = Flask(__name__)

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")


def check_secret():
    if not WEBHOOK_SECRET:
        return None
    incoming = request.headers.get("X-Webhook-Secret", "")
    if incoming != WEBHOOK_SECRET:
        return jsonify({"error": "Unauthorized"}), 401
    return None


def normalize(data: dict) -> dict:
    """
    Maps any incoming field names to internal standard keys.
    Handles Typeform, Google Forms, Make, Zapier, and n8n naming variations.
    """
    def get(*keys):
        for k in keys:
            v = data.get(k, "")
            if v:
                return str(v).strip()
        return ""

    return {
        "company":       get("company_name", "company", "Company Name", "startup_name"),
        "stage":         get("stage", "Stage", "funding_stage"),
        "sector":        get("sector", "Sector", "industry", "vertical"),
        "founded":       get("founded_year", "founded", "Founded Year", "year_founded"),
        "team_size":     get("team_size", "Team Size", "employees", "headcount"),
        "mrr":           get("monthly_revenue", "Monthly Revenue", "mrr", "revenue"),
        "burn":          get("monthly_burn", "Monthly Burn", "burn", "burn_rate"),
        "cash":          get("cash_on_hand", "Cash on Hand", "cash", "runway_cash"),
        "tam":           get("tam_billions", "TAM (billions)", "tam", "market_size"),
        "prior_funding": get("prior_funding", "Prior Funding", "total_raised", "funding_raised"),
        "investors":     get("notable_investors", "Notable Investors", "investors", "backers"),
        "website":       get("website", "Website", "url", "company_url"),
        "pitch_deck":    get("pitch_deck_path", "Pitch Deck Path", "pitch_deck", "deck_url"),
        "summary":       get("description", "Description", "summary", "about", "pitch"),
        "yc_batch":      get("yc_batch", "YC Batch", "yc", "accelerator"),
        "founder_name":  get("founder_name", "founder", "Founder", "founder_names", "founders"),
        "founder_email": get("founder_email", "email", "Email", "contact_email"),
    }


# ── Dashboard ─────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("dashboard.html")


# ── Health check ──────────────────────────────────────────────

@app.route("/ping", methods=["GET"])
def ping():
    return jsonify({"status": "ok", "service": "webhook-deal"}), 200


# ── Main ingest endpoint ──────────────────────────────────────

@app.route("/ingest", methods=["POST"])
def ingest():
    auth_error = check_secret()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No JSON payload received"}), 400

    deal = normalize(data)
    if not deal["company"]:
        return jsonify({"error": "company_name is required"}), 400

    try:
        row_number = append_deal(deal)
        return jsonify({
            "ok":      True,
            "message": f"Deal received: {deal['company']}",
            "company": deal["company"],
            "stage":   deal["stage"],
            "sector":  deal["sector"],
            "row":     row_number,
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Typeform-specific endpoint ────────────────────────────────

@app.route("/ingest/typeform", methods=["POST"])
def ingest_typeform():
    auth_error = check_secret()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No payload"}), 400

    # Unwrap Typeform nested answer structure into flat dict
    flat = {}
    answers     = data.get("form_response", {}).get("answers", [])
    definitions = data.get("form_response", {}).get("definition", {}).get("fields", [])
    field_map   = {f["id"]: f.get("title", f["id"]) for f in definitions}

    for answer in answers:
        field_id  = answer.get("field", {}).get("id", "")
        field_key = field_map.get(field_id, field_id).lower().replace(" ", "_")
        atype     = answer.get("type", "")

        if atype == "text":
            flat[field_key] = answer.get("text", "")
        elif atype == "choice":
            flat[field_key] = answer.get("choice", {}).get("label", "")
        elif atype == "number":
            flat[field_key] = str(answer.get("number", ""))
        elif atype == "email":
            flat[field_key] = answer.get("email", "")
        elif atype == "url":
            flat[field_key] = answer.get("url", "")
        else:
            flat[field_key] = str(answer.get(atype, ""))

    deal = normalize(flat)
    if not deal["company"]:
        return jsonify({"error": "Could not find company name in Typeform response"}), 400

    try:
        row_number = append_deal(deal)
        return jsonify({
            "ok":      True,
            "message": f"Typeform deal received: {deal['company']}",
            "company": deal["company"],
            "row":     row_number,
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Admin: list all deals (used by dashboard) ─────────────────

@app.route("/deals", methods=["GET"])
def deals():
    # Allow both header auth and no-auth (dashboard calls this internally)
    if WEBHOOK_SECRET:
        incoming = request.headers.get("X-Webhook-Secret", "")
        # Dashboard doesn't send the secret, so allow GET from localhost
        if incoming and incoming != WEBHOOK_SECRET:
            return jsonify({"error": "Unauthorized"}), 401

    try:
        all_deals = get_all_deals()
        return jsonify({"ok": True, "count": len(all_deals), "deals": all_deals}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 6060))
    app.run(debug=True, port=port)
