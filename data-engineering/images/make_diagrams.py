"""Draw the pipeline diagrams (needs: pip install playwright && playwright install chromium)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
CSS = """*{box-sizing:border-box;margin:0}body{font-family:Inter,Arial,sans-serif;background:#fff;color:#1c2733;width:1500px;padding:44px}
h1{font-size:28px;margin-bottom:6px}.sub{font-size:18px;color:#51606e;margin-bottom:30px}
.row{display:flex;align-items:stretch}.col{flex:1;display:flex;flex-direction:column}
.stage{font-size:15px;font-weight:600;color:#1B75BB;margin-bottom:12px}
.box{flex:1;border:1.5px solid #b9cadb;border-radius:10px;padding:18px;background:#f6f9fc;display:flex;flex-direction:column;justify-content:center}
.box b{font-size:20px;display:block;margin-bottom:8px}.box p{font-size:16px;line-height:1.45;color:#3c4a57}
.arr{width:50px;display:flex;align-items:center;justify-content:center;padding-top:30px}
.foot{margin-top:26px;border-top:1px solid #d9e1e8;padding-top:18px;font-size:17px;line-height:1.5;color:#3c4a57}.foot b{color:#1c2733}"""
ARR = '<div class="arr"><svg width="34" height="16"><path d="M1 8h28M23 2l7 6-7 6" fill="none" stroke="#51606e" stroke-width="2"/></svg></div>'
D = {
"01-appointments-fhir": ("Appointments: FHIR API to dashboard", "Scheduled batch, twice a day",
  [("Source", "FHIR R4 API", "Appointments, patients, practitioners, services, locations, availability"),
   ("Schedule and extract", "EventBridge + AWS Lambda", "Runs at midnight and noon. Flattens nested resources into rows"),
   ("Store", "BigQuery", "7 tables, queried with standard SQL"),
   ("Model", "Consolidated view", "Joins every dimension and turns codes into readable names"),
   ("Use", "Looker Studio", "Schedule, services, patient report and occupancy pages")],
  "<b>Why batch:</b> the decisions are daily, so streaming would add cost and failure points without changing any of them."),
"02-attendance-billing": ("Attendance and billing: two sources, one definition", "Scheduled batch with pre-aggregated views",
  [("Sources", "Clinical system API + files in S3", "Visits and invoices from the API, reference lists from Excel"),
   ("Extract", "AWS Lambda", "Reads both sources and loads them on a schedule"),
   ("Store", "BigQuery tables", "One row per service inside a visit; one row per invoice"),
   ("Model", "Pre-aggregated views", "Normalised names and one row per person per day, before any join"),
   ("Use", "Looker Studio", "Productivity, targets, sales and variable pay")],
  "<b>Problem solved:</b> joining visits to quotas row by row multiplied the totals. Aggregating both sides to the same grain first fixed it."),
"03-business-owned-sheets": ("Forms and sheets owned by the business", "No load job: the warehouse reads the sheet directly",
  [("Capture", "WhatsApp chatbot", "Collects the request and the channel it came from"),
   ("Hold", "Google Sheet", "The business team can see it and correct it"),
   ("Expose", "BigQuery external table", "Every column read as text, so a bad cell never breaks the load"),
   ("Model", "Typed view", "Parses dates, cleans ids and matches requests to sales"),
   ("Use", "Looker Studio", "Leads, conversion and monthly targets")],
  "<b>Trade-off:</b> slower than a native table, but the data is always current and there is no job to maintain."),
"04-call-records": ("Phone system logs to real calls", "Monthly file, processed with Python",
  [("Source", "Call detail records", "One row for every extension that rings"),
   ("Rebuild", "Python + pandas", "Groups rows into calls: answered, not answered or abandoned in the menu"),
   ("Store", "Clean call table", "One row per real call, with business hours flagged"),
   ("Use", "Looker Studio", "Answer rate, demand by hour and by weekday")],
  "<b>Problem solved:</b> counting log rows makes the team look far worse than it is, because one answered call can ring several extensions first."),
}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1500, "height": 400}, device_scale_factor=1.4)
    for f, (t, s, cols, foot) in D.items():
        c = ARR.join(f'<div class="col"><div class="stage">{a}</div><div class="box"><b>{h}</b><p>{x}</p></div></div>' for a, h, x in cols)
        pg.set_content(f'<meta charset="utf-8"><style>{CSS}</style><h1>{t}</h1><div class="sub">{s}</div><div class="row">{c}</div><div class="foot">{foot}</div>')
        pg.screenshot(path=str(HERE / f"{f}.png"), full_page=True)
    b.close()
