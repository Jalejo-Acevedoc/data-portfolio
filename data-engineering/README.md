# Pipeline designs

Four patterns I work with. The diagrams describe the design only: no real names, volumes or credentials.

## 1. Appointments: FHIR API to dashboard
![Appointments pipeline](images/01-appointments-fhir.png)

Before this, appointment data could only be seen inside the scheduling application. Runnable version: [fhir-pipeline-demo](fhir-pipeline-demo/).

## 2. Attendance and billing
![Attendance and billing pipeline](images/02-attendance-billing.png)

**My role:** I inherited the attendance pipeline without documentation, corrected and extended it, and replicated the pattern for billing.

Two problems worth telling:
- **Inflated totals.** Joining visits to quotas row by row multiplied the numbers. A view aggregated to one row per person per day fixed it.
- **Missing specialties.** Some professionals showed "N/A". The code was fine; the reference file was incomplete, so the fix belonged at the source.

## 3. Sheets owned by the business
![Sheets pipeline](images/03-business-owned-sheets.png)

## 4. Phone system logs
![Call records pipeline](images/04-call-records.png)

Runnable version: [call-reconstruction](call-reconstruction/).
