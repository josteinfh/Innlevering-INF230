CREATE TABLE locations (
    location_id    TEXT PRIMARY KEY,
    location_code  TEXT NOT NULL UNIQUE,
    location_name  TEXT NOT NULL
);

CREATE TABLE sensors (
    sensor_id      TEXT PRIMARY KEY,
    sensor_model   TEXT NOT NULL,
    label          TEXT NOT NULL
);

CREATE TABLE value_records (
    value_id         TEXT PRIMARY KEY,
    label            TEXT NOT NULL,
    value_quantity   NUMERIC(12,4) NOT NULL,
    value_unit       TEXT NOT NULL,
    coverage_factor  REAL NOT NULL CHECK (coverage_factor > 0),
    location_id      TEXT NOT NULL,
    CONSTRAINT fk_value_records_location
        FOREIGN KEY (location_id) REFERENCES locations (location_id)
);

CREATE TABLE errors (
    value_id                 TEXT PRIMARY KEY,
    error_value_id           TEXT NOT NULL,
    acceptance_threshold_id  TEXT NOT NULL,
    expanded_uncertainty     REAL NOT NULL CHECK (expanded_uncertainty >= 0),
    error_source             TEXT NOT NULL,
    CONSTRAINT fk_errors_value_supertype
        FOREIGN KEY (value_id) REFERENCES value_records (value_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_errors_observed_value
        FOREIGN KEY (error_value_id) REFERENCES value_records (value_id),
    CONSTRAINT fk_errors_acceptance_threshold
        FOREIGN KEY (acceptance_threshold_id) REFERENCES value_records (value_id)
);

CREATE TABLE uncertainty_components (
    value_id              TEXT PRIMARY KEY,
    uncertainty_value_id  TEXT NOT NULL,
    component_type        TEXT NOT NULL CHECK (
        component_type IN ('RandomNoise', 'TransmissionArtifact')
    ),
    CONSTRAINT fk_unc_comp_value_supertype
        FOREIGN KEY (value_id) REFERENCES value_records (value_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_unc_comp_sigma_value
        FOREIGN KEY (uncertainty_value_id) REFERENCES value_records (value_id)
);

CREATE TABLE ground_truth_targets (
    value_id            TEXT PRIMARY KEY,
    gtt_location_id     TEXT NOT NULL,
    reference_value_id  TEXT NOT NULL,
    CONSTRAINT fk_gtt_value_supertype
        FOREIGN KEY (value_id) REFERENCES value_records (value_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_gtt_target_location
        FOREIGN KEY (gtt_location_id) REFERENCES locations (location_id),
    CONSTRAINT fk_gtt_reference_value
        FOREIGN KEY (reference_value_id) REFERENCES value_records (value_id)
);

CREATE TABLE sensor_values (
    value_id    TEXT PRIMARY KEY,
    sensor_id   TEXT NOT NULL,
    CONSTRAINT fk_sensor_values_value
        FOREIGN KEY (value_id) REFERENCES value_records (value_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_sensor_values_sensor
        FOREIGN KEY (sensor_id) REFERENCES sensors (sensor_id)
        ON DELETE CASCADE
);

CREATE TABLE sensor_uncertainties (
    value_id    TEXT PRIMARY KEY,
    sensor_id   TEXT NOT NULL,
    CONSTRAINT fk_sensor_unc_value
        FOREIGN KEY (value_id) REFERENCES uncertainty_components (value_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_sensor_unc_sensor
        FOREIGN KEY (sensor_id) REFERENCES sensors (sensor_id)
        ON DELETE CASCADE
);
