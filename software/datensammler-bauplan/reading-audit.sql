BEGIN IMMEDIATE;
CREATE TABLE reading_audit (
    audit_id INTEGER PRIMARY KEY,
    changed_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    operation TEXT NOT NULL CHECK(operation IN ('UPDATE','DELETE')),
    reading_id INTEGER NOT NULL,
    old_row TEXT NOT NULL,
    new_row TEXT
);
CREATE INDEX reading_audit_reading ON reading_audit(reading_id, audit_id);
CREATE TRIGGER reading_audit_no_delete BEFORE DELETE ON reading_audit
BEGIN SELECT RAISE(ABORT,'Audit records are append-only'); END;
CREATE TRIGGER reading_audit_no_replace BEFORE INSERT ON reading_audit
WHEN EXISTS(SELECT 1 FROM reading_audit WHERE audit_id=NEW.audit_id)
BEGIN SELECT RAISE(ABORT,'Audit records are append-only'); END;
CREATE TRIGGER reading_audit_no_update BEFORE UPDATE ON reading_audit
BEGIN SELECT RAISE(ABORT,'Audit records are append-only'); END;
CREATE TRIGGER readings_audit_delete AFTER DELETE ON readings
BEGIN
    INSERT INTO reading_audit (operation, reading_id, old_row)
    VALUES ('DELETE', OLD.reading_id, json_object('reading_id', OLD.reading_id, 'meter_id', OLD.meter_id, 'received_at_utc', OLD.received_at_utc, 'meter_name', OLD.meter_name, 'medium', OLD.medium, 'total_kwh', OLD.total_kwh, 'total_m3', OLD.total_m3, 'payload_json', OLD.payload_json, 'fingerprint', hex(OLD.fingerprint)));
END;
CREATE TRIGGER readings_audit_update AFTER UPDATE ON readings
BEGIN
    INSERT INTO reading_audit (operation, reading_id, old_row, new_row)
    VALUES ('UPDATE', OLD.reading_id, json_object('reading_id', OLD.reading_id, 'meter_id', OLD.meter_id, 'received_at_utc', OLD.received_at_utc, 'meter_name', OLD.meter_name, 'medium', OLD.medium, 'total_kwh', OLD.total_kwh, 'total_m3', OLD.total_m3, 'payload_json', OLD.payload_json, 'fingerprint', hex(OLD.fingerprint)), json_object('reading_id', NEW.reading_id, 'meter_id', NEW.meter_id, 'received_at_utc', NEW.received_at_utc, 'meter_name', NEW.meter_name, 'medium', NEW.medium, 'total_kwh', NEW.total_kwh, 'total_m3', NEW.total_m3, 'payload_json', NEW.payload_json, 'fingerprint', hex(NEW.fingerprint)));
END;
CREATE TRIGGER readings_no_replace BEFORE INSERT ON readings
BEGIN
    SELECT RAISE(IGNORE) WHERE EXISTS(SELECT 1 FROM readings WHERE fingerprint=NEW.fingerprint);
    SELECT RAISE(ABORT,'Use UPDATE for existing readings') WHERE EXISTS(SELECT 1 FROM readings WHERE reading_id=NEW.reading_id);
END;
COMMIT;
