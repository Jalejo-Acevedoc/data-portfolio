# FHIR pipeline demo

Takes a nested healthcare API response and turns it into tables a dashboard can use. SQLite stands in for BigQuery, so no cloud account is needed.

```
python generate_fhir.py
python etl.py
```

## What it handles
- **Resent records.** The API repeats some appointments. Rows are keyed by id, so a repeat overwrites itself.
- **Missing dimensions.** Practitioners without a specialty stay in the results as "Unassigned". An inner join would have hidden their appointments.
- **Silent errors.** The run fails if appointments are lost, duplicated or multiplied by a join.

## Output
```
PASS no appointments lost or duplicated
PASS view keeps one row per appointment
PASS every appointment has a location
WARN 18.1% of appointments belong to a practitioner with no specialty (fix at the source)
```

## In production
Lambda replaces the script, EventBridge schedules it and BigQuery replaces SQLite.
