BEGIN IMMEDIATE;
CREATE TABLE water_faw_baseline (
    meter_id TEXT PRIMARY KEY,
    reference_date TEXT NOT NULL,
    offset_litres INTEGER NOT NULL,
    corrected_from TEXT NOT NULL,
    source TEXT NOT NULL
);
CREATE TABLE water_history_ir (
            meter_id TEXT NOT NULL,
            field_type TEXT NOT NULL CHECK(field_type IN ('stichtag','monat')),
            reading_date TEXT NOT NULL,
            original_litres INTEGER NOT NULL,
            source_file TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            imported_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            PRIMARY KEY(meter_id,field_type,reading_date,source_sha256)
        );
CREATE VIEW water_history_corrected AS
WITH RECURSIVE months(n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM months WHERE n < 15
), configured AS (
    SELECT r.reading_id, r.meter_id, r.meter_name, r.received_at_utc,
           r.payload_json, b.reference_date, b.offset_litres, b.corrected_from,
           b.source
    FROM readings r JOIN water_faw_baseline b USING (meter_id)
    WHERE r.medium = 'water'
), fields AS (
    SELECT c.*, 'stichtag' AS field_type, NULL AS months_ago,
           date(json_extract(payload_json, '$.reporting_date')) AS nominal_date,
           json_extract(payload_json, '$.consumption_at_reporting_date_m3') AS original_m3
    FROM configured c
    UNION ALL
    SELECT c.*, 'monat', m.n,
           date(json_extract(payload_json, '$.meter_datetime'), 'start of month',
                printf('-%d months', m.n - 1), '-1 day'),
           json_extract(payload_json, printf('$.consumption_%d_months_ago_m3', m.n))
    FROM configured c CROSS JOIN months m
)
SELECT reading_id, meter_id, meter_name, received_at_utc, field_type, months_ago,
       CASE WHEN field_type = 'stichtag' THEN nominal_date END AS reporting_date,
       CASE WHEN field_type = 'monat' THEN substr(nominal_date, 1, 7) END AS month_period,
       original_m3,
       CASE WHEN nominal_date IS NULL OR nominal_date < reference_date THEN NULL
            WHEN nominal_date < corrected_from THEN offset_litres / 1000.0
            ELSE 0.0 END AS offset_m3,
       CASE WHEN nominal_date IS NULL OR nominal_date < reference_date THEN NULL
            WHEN nominal_date < corrected_from
                 THEN (CAST(round(original_m3 * 1000) AS INTEGER) + offset_litres) / 1000.0
            ELSE original_m3 END AS corrected_m3,
       CASE WHEN nominal_date IS NULL THEN 'periode_unbekannt'
            WHEN nominal_date < reference_date THEN 'vor_faw_montage'
            WHEN nominal_date < corrected_from THEN 'faw_nullbasis_korrigiert'
            ELSE 'bereits_korrigiert' END AS correction_status,
       source AS reference_source
FROM fields
WHERE typeof(original_m3) IN ('integer', 'real');
CREATE VIEW water_history_ir_corrected AS
        SELECT i.meter_id, i.field_type, i.reading_date, i.original_litres / 1000.0 AS original_m3,
               CASE WHEN i.reading_date >= b.reference_date AND i.reading_date < b.corrected_from
                    THEN b.offset_litres / 1000.0 ELSE NULL END AS offset_m3,
               CASE WHEN i.reading_date >= b.reference_date AND i.reading_date < b.corrected_from
                    THEN (i.original_litres+b.offset_litres) / 1000.0 ELSE NULL END AS corrected_m3,
               i.source_file, i.source_sha256, i.imported_at_utc, b.source AS reference_source
        FROM water_history_ir i JOIN water_faw_baseline b USING(meter_id);
COMMIT;
