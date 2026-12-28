"""Create a synthetic FHIR R4 bundle (no real people) with the defects real APIs have."""
import json, random
from datetime import datetime, timedelta

random.seed(7)
STATUS = ["fulfilled"] * 74 + ["cancelled"] * 15 + ["noshow"] * 6 + ["booked"] * 5
SERVICES = ["General medicine", "Psychology", "Nutrition", "Sports medicine"]

entries = []
def add(r): entries.append({"resource": r})

for i in range(1, 401):
    add({"resourceType": "Patient", "id": f"pat-{i}", "gender": random.choice(["female", "male"]),
         "birthDate": f"{random.randint(1950, 2005)}-{random.randint(1,12):02d}-15"})
for i in range(1, 13):
    r = {"resourceType": "Practitioner", "id": f"prac-{i}", "name": [{"text": f"Practitioner {i:02d}"}]}
    if i % 6:  # two practitioners arrive with no specialty, on purpose
        r["qualification"] = [{"code": {"text": random.choice(SERVICES)}}]
    add(r)
for i, n in enumerate(["North site", "South site"], 1):
    add({"resourceType": "Location", "id": f"loc-{i}", "name": n})

start = datetime(2026, 1, 5, 7)
for i in range(1, 2001):
    t = start + timedelta(days=random.randint(0, 89), minutes=30 * random.randint(0, 17))
    a = {"resourceType": "Appointment", "id": f"apt-{i}", "status": random.choice(STATUS),
         "serviceType": [{"text": random.choice(SERVICES)}], "start": t.isoformat() + "-05:00",
         "participant": [{"actor": {"reference": f"Patient/pat-{random.randint(1,400)}"}},
                         {"actor": {"reference": f"Practitioner/prac-{random.randint(1,12)}"}},
                         {"actor": {"reference": f"Location/loc-{random.choice([1,1,1,2])}"}}]}
    add(a)
    if i % 50 == 0:  # the API resends some records
        add(a)

json.dump({"resourceType": "Bundle", "type": "collection", "entry": entries}, open("bundle.json", "w"))
print(f"bundle.json: {len(entries)} resources")
