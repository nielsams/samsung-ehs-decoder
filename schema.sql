-- Samsung EHS Decoder — PostgreSQL schema
-- Stores decoded heat pump data, one table per unit type.

CREATE TABLE IF NOT EXISTS heatpump_outdoor_unit_data (
    id                          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    decoder_version             DOUBLE PRECISION NOT NULL,
    source                      TEXT NOT NULL,
    destination                 TEXT NOT NULL,
    timestamp                   TIMESTAMPTZ NOT NULL,

    -- Temperatures (°C)
    outdoor_temperature         DOUBLE PRECISION,
    condenser_in_temperature    DOUBLE PRECISION,
    condenser_out_temperature   DOUBLE PRECISION,
    eva_in_temperature          DOUBLE PRECISION,
    eva_out_temperature         DOUBLE PRECISION,
    suction_temperature         DOUBLE PRECISION,
    discharge_target_temperature DOUBLE PRECISION,
    tw1_temperature             DOUBLE PRECISION,
    tw2_temperature             DOUBLE PRECISION,

    -- Mechanical
    compressor_frequency        INTEGER,
    target_compressor_frequency INTEGER,
    fan_1_speed                 INTEGER,
    fan_2_speed                 INTEGER,
    eev_position                INTEGER,

    -- Power / Energy
    power_usage                 DOUBLE PRECISION,
    energy_consumption          DOUBLE PRECISION,

    -- Error
    error_code                  TEXT
);

CREATE TABLE IF NOT EXISTS heatpump_indoor_unit_data (
    id                          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    decoder_version             DOUBLE PRECISION NOT NULL,
    source                      TEXT NOT NULL,
    destination                 TEXT NOT NULL,
    timestamp                   TIMESTAMPTZ NOT NULL,

    -- Temperatures (°C)
    leaving_water_temperature           DOUBLE PRECISION,
    return_water_temperature            DOUBLE PRECISION,
    flow_set_point_temperature          DOUBLE PRECISION,
    water_law_target_temperature        DOUBLE PRECISION,
    compressor_dhw_standard_temperature DOUBLE PRECISION,

    -- Sensors
    flow_rate                   DOUBLE PRECISION,
    water_pump_speed            INTEGER,

    -- Power / Energy
    power_generation            DOUBLE PRECISION,
    energy_generation           DOUBLE PRECISION,

    -- DHW timing (minutes)
    dhw_min_operating_time      DOUBLE PRECISION,
    dhw_max_operating_time      DOUBLE PRECISION,

    -- Error
    error_code                  TEXT
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_outdoor_timestamp ON outdoor_unit_data (timestamp);
CREATE INDEX IF NOT EXISTS idx_indoor_timestamp  ON indoor_unit_data (timestamp);
