DROP VIEW IF EXISTS v_location_summary;
DROP VIEW IF EXISTS v_appointments;

-- One row per appointment. LEFT JOINs: a missing dimension must never hide an appointment.
CREATE VIEW v_appointments AS
SELECT a.appointment_id, a.date, a.hour, a.status, a.service,
       l.name AS location,
       p.name AS practitioner,
       COALESCE(p.specialty, 'Unassigned') AS specialty,
       a.patient_id
FROM appointments a
LEFT JOIN practitioners p USING (practitioner_id)
LEFT JOIN locations     l USING (location_id);

-- Pre-aggregated for the dashboard. No-show rate only counts appointments that were due.
CREATE VIEW v_location_summary AS
SELECT location,
       COUNT(*) AS total,
       SUM(status = 'fulfilled') AS attended,
       ROUND(100.0 * SUM(status = 'noshow') / SUM(status IN ('fulfilled', 'noshow')), 1) AS noshow_pct
FROM v_appointments
GROUP BY location;
