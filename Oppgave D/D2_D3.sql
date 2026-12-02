CREATE TABLE kraftverk (
    navn VARCHAR(30) NOT NULL,
    kraftverk_id VARCHAR(10) NOT NULL,
    lokasjon VARCHAR(30) NOT NULL, 
    energikilde VARCHAR(30) NOT NULL,
    CONSTRAINT pk_kraftverk PRIMARY KEY (kraftverk_id),
    CONSTRAINT uk_kraftverk UNIQUE (navn, kraftverk_id)
);


CREATE TABLE målinger (
    navn VARCHAR(30) NOT NULL,
    kraftverk_id VARCHAR(10) NOT NULL,
    kategori VARCHAR(15) CHECK (kategori IN ('Empirisk', 'Forventet', 'Residual')),
    målt_verdi FLOAT NOT NULL,
    er_gyldig BOOLEAN NOT NULL, 
    tidspunkt DATE NOT NULL,
    periode VARCHAR(20),
    usikkerhets_margin FLOAT NOT NULL, 
    måleenhet VARCHAR(20) NOT NULL, 
    har_avvik BOOLEAN,
    avvik_verdi FLOAT,
    CONSTRAINT pk_målinger PRIMARY KEY (navn, kraftverk_id, kategori, tidspunkt),
    CONSTRAINT fk_målinger FOREIGN KEY (navn, kraftverk_id) 
        REFERENCES kraftverk(navn, kraftverk_id)
);


INSERT INTO kraftverk (navn, kraftverk_id, lokasjon, energikilde)
VALUES 
    ('Alta Vannkraftverk', 'KRAFT-001', 'Nord', 'Vann'),
    ('Smøla Vindkraftverk', 'KRAFT-002', 'Sør', 'Vind');


INSERT INTO målinger (navn, kraftverk_id, kategori, målt_verdi, er_gyldig, tidspunkt, periode, usikkerhets_margin, måleenhet, har_avvik, avvik_verdi) 
VALUES
    ('Alta Vannkraftverk', 'KRAFT-001', 'Empirisk', 450.5, TRUE, '2026-03-01', 'q1_2026', 2.5, 'Mwh', NULL, NULL),

    ('Alta Vannkraftverk', 'KRAFT-001', 'Forventet', 600.0, TRUE, '2026-03-01', 'q1_2026', 2.5, 'Mwh', NULL, NULL),

    ('Alta Vannkraftverk', 'KRAFT-001', 'Residual', -149.5, TRUE, '2026-03-01', 'q1_2026', 2.5, 'Mwh', TRUE, -149.5),

    ('Smøla Vindkraftverk', 'KRAFT-002', 'Empirisk', 120.0, TRUE, '2026-03-01', 'q1_2026', 1.0, 'Mwh', NULL, NULL),

    ('Smøla Vindkraftverk', 'KRAFT-002', 'Forventet', 120.0, TRUE, '2026-03-01', 'q1_2026', 1.0, 'Mwh', NULL, NULL),

    ('Smøla Vindkraftverk', 'KRAFT-002', 'Residual', 0.0, TRUE, '2026-03-01', 'q1_2026', 1.0, 'Mwh', FALSE, 0.0);