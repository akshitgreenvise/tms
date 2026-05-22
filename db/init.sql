BEGIN;

CREATE TABLE IF NOT EXISTS transformers (
    id SERIAL PRIMARY KEY,
    unit_id VARCHAR(32) UNIQUE,
    name VARCHAR(128),
    location TEXT,
    capacity_kva NUMERIC,
    capacity_mva NUMERIC,
    installed_date TIMESTAMPTZ,
    status VARCHAR(32) DEFAULT 'active',
    voltage VARCHAR(64),
    age_years INTEGER DEFAULT 0,
    substation_id INTEGER
);

ALTER TABLE transformers ADD COLUMN IF NOT EXISTS location TEXT;
ALTER TABLE transformers ADD COLUMN IF NOT EXISTS capacity_kva NUMERIC;
ALTER TABLE transformers ADD COLUMN IF NOT EXISTS installed_date TIMESTAMPTZ;
ALTER TABLE transformers ADD COLUMN IF NOT EXISTS status VARCHAR(32) DEFAULT 'active';

CREATE TABLE IF NOT EXISTS sensor_readings (
    id SERIAL PRIMARY KEY,
    transformer_id INTEGER NOT NULL,
    sensor_type VARCHAR(64) NOT NULL,
    value NUMERIC NOT NULL,
    unit VARCHAR(32) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    recorded_at TIMESTAMPTZ,
    health NUMERIC,
    lug_temp NUMERIC,
    winding_temp NUMERIC,
    oil_level NUMERIC,
    oil_temp NUMERIC,
    phase_r_i NUMERIC,
    phase_y_i NUMERIC,
    phase_b_i NUMERIC,
    phase_r_v NUMERIC,
    phase_y_v NUMERIC,
    phase_b_v NUMERIC,
    load_pct NUMERIC,
    power_factor NUMERIC,
    frequency_hz NUMERIC,
    status VARCHAR(32)
);

ALTER TABLE sensor_readings ADD COLUMN IF NOT EXISTS sensor_type VARCHAR(64) NOT NULL DEFAULT 'temperature';
ALTER TABLE sensor_readings ADD COLUMN IF NOT EXISTS value NUMERIC;
ALTER TABLE sensor_readings ADD COLUMN IF NOT EXISTS unit VARCHAR(32) DEFAULT 'unknown';
ALTER TABLE sensor_readings ADD COLUMN IF NOT EXISTS timestamp TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE sensor_readings ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();

CREATE INDEX IF NOT EXISTS idx_sensor_readings_transformer_timestamp ON sensor_readings (transformer_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_type_timestamp ON sensor_readings (sensor_type, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_sensor_readings_transformer_recorded_at ON sensor_readings (transformer_id, recorded_at DESC);

INSERT INTO transformers (unit_id, name, location, capacity_kva, installed_date, status)
SELECT 'TXF-001', 'North Yard Transformer', 'North Substation', 2500, NOW() - INTERVAL '5 years', 'active'
WHERE NOT EXISTS (SELECT 1 FROM transformers);

INSERT INTO transformers (unit_id, name, location, capacity_kva, installed_date, status)
SELECT 'TXF-002', 'East Field Transformer', 'East Substation', 1800, NOW() - INTERVAL '3 years', 'active'
WHERE NOT EXISTS (SELECT 1 FROM transformers WHERE unit_id = 'TXF-002');

INSERT INTO transformers (unit_id, name, location, capacity_kva, installed_date, status)
SELECT 'TXF-003', 'West Loop Transformer', 'West Substation', 2200, NOW() - INTERVAL '4 years', 'active'
WHERE NOT EXISTS (SELECT 1 FROM transformers WHERE unit_id = 'TXF-003');

COMMIT;
