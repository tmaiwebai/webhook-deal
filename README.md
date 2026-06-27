# webhook-deal

Webhook intake pipeline for VC deal flow. Receives founder pitch submissions from a Google Form, Typeform, or any automation tool (Make, Zapier, n8n), writes them to Google Sheets, and displays them on a live intake dashboard.

## What it does

1. Founder fills out a Google Form with their startup details
2. Google Apps Script (or Make/Zapier/n8n) sends the data to this app via webhook
3. App writes the deal to a Google Sheet automatically
4. Live dashboard at `http://localhost:6060` shows all incoming deals in real time

---

## Requirements

- Python 3.8+
- A Google account (for Google Sheets + Google Form)
- A Google Cloud service account with credentials
- An Anthropic API key (optional — only needed if connecting to deal-flow-qualifier for scoring)

---

## Project Structure

```
webhook-deal/
├── app.py                ← Flask server: /, /ping, /ingest, /ingest/typeform, /deals
├── sheets/
│   ├── __init__.py
│   ├── writer.py         ← appends deal rows to Google Sheets
│   └── reader.py         ← reads all deals (used by dashboard)
├── templates/
│   └── dashboard.html    ← live intake dashboard
├── credentials.json      ← Google service account key (not committed to git)
├── .env                  ← environment variables (not committed to git)
├── .env.example          ← template for .env
├── .gitignore
└── requirements.txt
```

---

## Setup

### Step 1 — Create project folder and subfolders

```bash
mkdir C:\projects\python\webhook-deal
cd /c/projects/python/webhook-deal
mkdir sheets templates
```

### Step 2 — Place downloaded files into correct subfolders

After downloading all files, move them into place:

```bash
mv writer.py sheets/
mv reader.py sheets/
mv dashboard.html templates/
touch sheets/__init__.py
```

Verify the structure is correct:

```bash
find . -type f -name "*.py" | sort
```

Should show:
```
./app.py
./sheets/__init__.py
./sheets/reader.py
./sheets/writer.py
```

---

### Step 3 — Set up Google Cloud service account

This gives the app permission to read and write your Google Sheet.

1. Go to **console.cloud.google.com**
2. Create a new project (or use an existing one)
3. Go to **APIs & Services → Enable APIs**
   - Enable: **Google Sheets API**
   - Enable: **Google Drive API**
4. Go to **APIs & Services → Credentials**
5. Click **Create Credentials → Service Account**
   - Name it anything (e.g. `webhook-deal-sa`)
   - Click through to finish
6. Click the service account you just created → **Keys tab**
7. Click **Add Key → Create new key → JSON**
8. Download the JSON file
9. Rename it to `credentials.json`
10. Move it into your project folder: `C:\projects\python\webhook-deal\credentials.json`
11. Open the file and copy the `client_email` value — you will need it in Step 5

---

### Step 4 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` in VS Code:
```bash
code .env
```

Set the values:
```
PORT=6060
WEBHOOK_SECRET=your_secret_here
```

- `PORT` — the port the app runs on (6060 by default)
- `WEBHOOK_SECRET` — any string you choose, acts as a password for the webhook. You will use this same value in Google Apps Script, Make, Zapier, or n8n when sending data to the app.

Example:
```
PORT=6060
WEBHOOK_SECRET=test
```

---

### Step 5 — Create Google Sheet

1. Go to **sheets.google.com** → Create a new blank spreadsheet
2. Name it exactly: `webhook-deal`
3. Click **Share** (top right)
4. Paste the `client_email` from your `credentials.json` file
5. Set permission to **Editor**
6. Click **Send**

No need to create any tabs — the app creates the `Deal-Submissions` tab automatically on first run.

---

### Step 6 — Install dependencies

```bash
pip install -r requirements.txt
```

---

### Step 7 — Run the app

```bash
python app.py
```

You should see:
```
* Running on http://127.0.0.1:6060
```

Open `http://localhost:6060` in your browser — the dashboard is live.

---

### Step 8 — Test the webhook locally

Before connecting any form or automation tool, confirm the app is working:

```bash
curl -X POST http://localhost:6060/ingest \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: your_secret_here" \
  -d "{\"company_name\": \"Test Co\", \"stage\": \"Seed\", \"sector\": \"AI\", \"description\": \"Test deal.\"}"
```

Expected response:
```json
{ "ok": true, "company": "Test Co", "stage": "Seed", "row": 2 }
```

Refresh `http://localhost:6060` — the deal should appear in the dashboard table and in your Google Sheet.

---

## Connect a Google Form (no third-party tools needed)

### Step 1 — Create the Google Form

Go to **forms.google.com** → Blank form. Add these questions:

| Question           | Type     |
|--------------------|----------|
| Company Name       | Short answer |
| Stage              | Dropdown (Pre-Seed, Seed, Series A, Series B) |
| Sector             | Short answer |
| Founded Year       | Short answer |
| Team Size          | Short answer |
| Monthly Revenue    | Short answer |
| Monthly Burn       | Short answer |
| Cash on Hand       | Short answer |
| TAM (billions)     | Short answer |
| Prior Funding      | Short answer |
| Notable Investors  | Short answer |
| Website            | Short answer |
| Description        | Paragraph |
| YC Batch           | Short answer |
| Founder Name       | Short answer |
| Founder Email      | Short answer |

### Step 2 — Get a public URL for your app

Your app runs on `localhost:6060` which is only reachable on your own machine. To receive form submissions you need a public URL.

Install and run ngrok:
```bash
winget install ngrok.ngrok
ngrok http 6060
```

Sign up for a free account at **dashboard.ngrok.com/signup**, then authenticate:
```bash
ngrok config add-authtoken YOUR_TOKEN_HERE
ngrok http 6060
```

Copy the public URL shown — example: `https://abc123.ngrok-free.app`

Note: the ngrok URL changes every time you restart it on the free plan. Update your Apps Script URL whenever you restart ngrok.

### Step 3 — Add Apps Script trigger to the Google Form

1. Open your Google Form
2. Click the 3-dot menu (top right) → **Script editor**
3. Delete any existing code and paste this:

```javascript
function onFormSubmit(e) {
  var answers = e.namedValues;

  var payload = {
    company_name:      answers["Company Name"][0],
    stage:             answers["Stage"][0],
    sector:            answers["Sector"][0],
    founded_year:      answers["Founded Year"][0],
    team_size:         answers["Team Size"][0],
    monthly_revenue:   answers["Monthly Revenue"][0],
    monthly_burn:      answers["Monthly Burn"][0],
    cash_on_hand:      answers["Cash on Hand"][0],
    tam_billions:      answers["TAM (billions)"][0],
    prior_funding:     answers["Prior Funding"][0],
    notable_investors: answers["Notable Investors"][0],
    website:           answers["Website"][0],
    description:       answers["Description"][0],
    yc_batch:          answers["YC Batch"][0],
    founder_name:      answers["Founder Name"][0],
    founder_email:     answers["Founder Email"][0]
  };

  var options = {
    method: "post",
    contentType: "application/json",
    headers: { "X-Webhook-Secret": "your_secret_here" },
    payload: JSON.stringify(payload)
  };

  UrlFetchApp.fetch("https://your-ngrok-url.ngrok-free.app/ingest", options);
}
```

4. Replace `your_secret_here` with your `WEBHOOK_SECRET` from `.env`
5. Replace `https://your-ngrok-url.ngrok-free.app` with your actual ngrok URL
6. Click **Save** (floppy disk icon)
7. Click the **clock icon** (Triggers) → **Add Trigger**
   - Choose function: `onFormSubmit`
   - Event source: `From form`
   - Event type: `On form submit`
   - Click **Save**
8. Google will ask you to authorize — click through and allow

### Step 4 — Submit a test form response

1. Open your Google Form → click the eye icon (Preview) to open it
2. Fill in all fields with test data
3. Click Submit
4. Check your dashboard at `http://localhost:6060` — the deal should appear within seconds
5. Check your Google Sheet `webhook-deal → Deal-Submissions` — the row should be there

---

## Connect via Make.com (alternative to Apps Script)

1. Go to **make.com** → New Scenario
2. Add trigger: **Google Forms → Watch Responses** (connect your Google account)
3. Add module: **HTTP → Make a Request**
   - URL: `https://your-ngrok-url.ngrok-free.app/ingest`
   - Method: `POST`
   - Headers: `Content-Type: application/json`, `X-Webhook-Secret: your_secret_here`
   - Body type: `Raw` → `JSON`
   - Map each Google Form field to the payload keys below
4. Turn the Scenario **ON**
5. Submit the form → deal appears in dashboard and sheet

---

## Connect via Zapier (alternative to Apps Script)

1. Go to **zapier.com** → New Zap
2. Trigger: **Google Forms → New Response in Spreadsheet**
3. Action: **Webhooks by Zapier → POST**
   - URL: `https://your-ngrok-url.ngrok-free.app/ingest`
   - Payload Type: `JSON`
   - Headers: `X-Webhook-Secret: your_secret_here`
   - Data: map form fields to payload keys below
4. Turn the Zap **ON**

---

## Payload Format

This is the JSON structure the app accepts at `/ingest`. Only `company_name` is required:

```json
{
  "company_name":      "Acme AI",
  "stage":             "Seed",
  "sector":            "B2B SaaS",
  "founded_year":      "2023",
  "team_size":         "8",
  "monthly_revenue":   "$12K",
  "monthly_burn":      "$20K",
  "cash_on_hand":      "$500K",
  "tam_billions":      "50",
  "prior_funding":     "$500K",
  "notable_investors": "Y Combinator",
  "website":           "acmeai.com",
  "pitch_deck_path":   "",
  "description":       "Automates invoice processing for SMBs using LLMs...",
  "yc_batch":          "W25",
  "founder_name":      "Jane Smith",
  "founder_email":     "jane@acmeai.com"
}
```

The app auto-normalizes common field name variations — `company`, `Company Name`, and `startup_name` all map to the same field, so naming differences between tools don't matter.

---

## Endpoints

| Endpoint           | Method | Purpose                                                     |
|--------------------|--------|-------------------------------------------------------------|
| `/`                | GET    | Live intake dashboard                                       |
| `/ping`            | GET    | Health check — returns `{"status": "ok"}`                  |
| `/ingest`          | POST   | Receive a deal submission (JSON payload)                    |
| `/ingest/typeform` | POST   | Typeform-specific endpoint (auto-unwraps nested structure)  |
| `/deals`           | GET    | Returns all deals as JSON — used by the dashboard           |

---

## Dashboard

Open `http://localhost:6060` after running `python app.py`.

- **Stats bar** — total deals, today's count, unique sectors, YC-backed count, latest stage
- **Deal table** — newest first, NEW badge on most recent submission, click any row to expand
- **Detail panel** — all 18 fields including financials, founder contact, and description
- **Activity log** — timestamps every load and error
- **Auto-refresh** — polls every 30 seconds, new deals appear automatically

---

## Google Sheet — Deal-Submissions columns

The tab is created automatically on first run with these columns:

| Column             | Source                         |
|--------------------|--------------------------------|
| Timestamp          | Auto — date/time of submission |
| Company Name       | Payload: company_name          |
| Stage              | Payload: stage                 |
| Sector             | Payload: sector                |
| Founded Year       | Payload: founded_year          |
| Team Size          | Payload: team_size             |
| Monthly Revenue    | Payload: monthly_revenue       |
| Monthly Burn       | Payload: monthly_burn          |
| Cash on Hand       | Payload: cash_on_hand          |
| TAM (billions)     | Payload: tam_billions          |
| Prior Funding      | Payload: prior_funding         |
| Notable Investors  | Payload: notable_investors     |
| Website            | Payload: website               |
| Pitch Deck Path    | Payload: pitch_deck_path       |
| Description        | Payload: description           |
| YC Batch           | Payload: yc_batch              |
| Founder Name       | Payload: founder_name          |
| Founder Email      | Payload: founder_email         |

---

## Git setup

Initialize and push to GitHub:

```bash
cd /c/projects/python/webhook-deal
git init
git add .
git status   # verify credentials.json and .env are NOT listed
git commit -m "Initial commit: webhook-deal"
git remote add origin https://github.com/YOUR_USERNAME/webhook-deal.git
git branch -M main
git push -u origin main
```

If `credentials.json` or `.env` appear in `git status`, stop and run:
```bash
git rm --cached credentials.json
git rm --cached .env
```

Then commit again before pushing.
