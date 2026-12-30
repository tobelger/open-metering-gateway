"""FAW diagnostic views and read-only dashboard queries."""
CODES = (
    (0, "VOLUME_DETECTION_COILS_DEFECT", "Spule defekt", 1),
    (1, "RESET", "Reset", 0),
    (2, "CRC_ERROR", "Checksummenfehler", 1),
    (3, "REMOVAL_DETECTED", "Aufsatzerkennung", 1),
    (4, "MAGNETIC_MANIPULATION", "Magnetische Manipulation", 1),
    (5, "LEAKAGE", "Leckage", 1),
    (6, "BLOCKED", "Blockade", 1),
    (7, "REVERSE_FLOW", "Zu hohes Rücklaufvolumen", 1),
)
SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS faw_error_codes (
    bit INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL,
    important INTEGER NOT NULL
);
CREATE VIEW IF NOT EXISTS faw_status AS
SELECT reading_id, meter_id, meter_name, received_at_utc,
       json_extract(payload_json, '$.status') AS original_status
FROM readings
WHERE medium='water' AND json_extract(payload_json, '$.meter')='engelmann_faw';
CREATE VIEW IF NOT EXISTS faw_error_flags AS
SELECT s.*, c.bit, (1 << c.bit) AS bit_value, c.code, c.label, c.important
FROM faw_status s JOIN faw_error_codes c
ON instr(' ' || s.original_status || ' ', ' ' || c.code || ' ') > 0;
CREATE VIEW IF NOT EXISTS faw_error_readings AS
SELECT s.*,
       CASE WHEN s.original_status='OK' OR EXISTS(
           SELECT 1 FROM faw_error_flags f WHERE f.reading_id=s.reading_id
       ) THEN coalesce((
           SELECT sum(f.bit_value) FROM faw_error_flags f WHERE f.reading_id=s.reading_id
       ),0) END AS known_error_mask
FROM faw_status s;
CREATE TABLE IF NOT EXISTS faw_alert_cursor (
    meter_id TEXT PRIMARY KEY, received_at_utc TEXT NOT NULL,
    reading_id INTEGER NOT NULL, codes TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS faw_alert_events (
    event_id INTEGER PRIMARY KEY,
    reading_id INTEGER NOT NULL, meter_id TEXT NOT NULL, meter_name TEXT,
    received_at_utc TEXT NOT NULL, code TEXT NOT NULL, label TEXT NOT NULL,
    emailed_at_utc TEXT, UNIQUE(reading_id,code)
);
"""


def install(db):
    try:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO faw_error_codes VALUES (?,?,?,?) ON CONFLICT DO NOTHING", CODES)
        if tuple(db.execute("SELECT * FROM faw_error_codes ORDER BY bit")) != CODES:
            raise RuntimeError("FAW bitmap differs from the configured mapping")
        db.commit()
    except Exception:
        db.rollback()
        raise


def snapshot(db, rooms):
    slots = {room["water"]: room["name"] for room in rooms if room.get("water")}
    latest = []
    history = []
    for meter, name in slots.items():
        row = db.execute("""
            SELECT reading_id,received_at_utc,original_status,known_error_mask
            FROM faw_error_readings WHERE meter_id=? ORDER BY received_at_utc DESC, reading_id DESC LIMIT 1
        """, (meter,)).fetchone()
        if row:
            rid, at, status, mask = row
            flags = [dict(code=c, label=l, important=bool(i)) for c,l,i in db.execute(
                "SELECT code,label,important FROM faw_error_flags WHERE reading_id=? ORDER BY bit", (rid,))]
            latest.append(dict(meter=meter, room=name, at=at, status=status, mask=mask, flags=flags))
        else:
            latest.append(dict(meter=meter, room=name, at=None, status=None, mask=None, flags=[]))
        for bit, code, label, count, first, last in db.execute("""
            SELECT bit,code,label,count(*),min(received_at_utc),max(received_at_utc)
            FROM faw_error_flags
            WHERE meter_id=? AND received_at_utc >= strftime('%Y-%m-%dT%H:%M:%fZ','now','-90 days')
            GROUP BY bit, code, label
        """, (meter,)):
            history.append(dict(meter=meter, room=name, bit=bit, code=code, label=label,
                                count=count, first=first, last=last))
    return dict(codes=[dict(bit=b,code=c,label=l,important=bool(i)) for b,c,l,i in CODES],
                latest=latest, history=sorted(history,key=lambda r:r["last"],reverse=True))
