"""Flatten nested FHIR resources into tables, load them, build the view, check the result.

SQLite stands in for BigQuery so anyone can run this without a cloud account.
"""
import json, sqlite3
from pathlib import Path

def ref(appt, kind):
    """'Patient/pat-3' -> 'pat-3' for the participant of the requested kind."""
    for p in appt.get("participant", []):
        r = p.get("actor", {}).get("reference", "")
        if r.startswith(kind + "/"):
            return r.split("/", 1)[1]
    return None

def text(items):
    return items[0].get("text") if items else None

def flatten(bundle):
    out = {"patients": {}, "practitioners": {}, "locations": {}, "appointments": {}}
    for e in bundle["entry"]:
        r = e["resource"]; k = r["resourceType"]; i = r["id"]
        # keyed by id: a resent record overwrites itself instead of duplicating
        if k == "Patient":
            out["patients"][i] = (i, r.get("gender"), r.get("birthDate"))
        elif k == "Practitioner":
            q = r.get("qualification")
            out["practitioners"][i] = (i, text(r.get("name")), q[0]["code"]["text"] if q else None)
        elif k == "Location":
            out["locations"][i] = (i, r["name"])
        elif k == "Appointment":
            out["appointments"][i] = (i, r["status"], text(r.get("serviceType")), r["start"][:10],
                                      int(r["start"][11:13]), ref(r, "Patient"),
                                      ref(r, "Practitioner"), ref(r, "Location"))
    return {t: list(rows.values()) for t, rows in out.items()}

DDL = {
    "patients": "patient_id TEXT PRIMARY KEY, gender TEXT, birth_date TEXT",
    "practitioners": "practitioner_id TEXT PRIMARY KEY, name TEXT, specialty TEXT",
    "locations": "location_id TEXT PRIMARY KEY, name TEXT",
    "appointments": "appointment_id TEXT PRIMARY KEY, status TEXT, service TEXT, date TEXT, "
                    "hour INTEGER, patient_id TEXT, practitioner_id TEXT, location_id TEXT",
}

def main():
    bundle = json.loads(Path("bundle.json").read_text())
    tables = flatten(bundle)
    db = sqlite3.connect("warehouse.db")
    for t, cols in DDL.items():
        db.execute(f"DROP TABLE IF EXISTS {t}")
        db.execute(f"CREATE TABLE {t} ({cols})")
        db.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(cols.split(',')))})", tables[t])
        print(f"loaded {t:14s} {len(tables[t]):>5} rows")
    db.executescript(Path("views.sql").read_text())

    one = lambda q: db.execute(q).fetchone()[0]
    source_ids = len({e["resource"]["id"] for e in bundle["entry"]
                      if e["resource"]["resourceType"] == "Appointment"})
    checks = {
        "no appointments lost or duplicated": one("SELECT COUNT(*) FROM appointments") == source_ids,
        "view keeps one row per appointment":
            one("SELECT COUNT(*) FROM v_appointments") == one("SELECT COUNT(*) FROM appointments"),
        "every appointment has a location":
            one("SELECT COUNT(*) FROM v_appointments WHERE location IS NULL") == 0,
    }
    print()
    for name, ok in checks.items():
        print("PASS" if ok else "FAIL", name)
    miss = one("SELECT 100.0*AVG(specialty='Unassigned') FROM v_appointments")
    print(f"WARN {miss:.1f}% of appointments belong to a practitioner with no specialty (fix at the source)")
    print("\nlocation     total  attended  no-show %")
    for r in db.execute("SELECT * FROM v_location_summary"):
        print(f"{r[0]:12s} {r[1]:>5} {r[2]:>9} {r[3]:>9}")
    db.commit()
    assert all(checks.values())

if __name__ == "__main__":
    main()
