
CREATE TABLE kraftverk (
    navn VARCHAR(30) NOT NULL,
    kraftverk_id VARCHAR(10) NOT NULL,
    lokasjon VARCHAR(30) NOT NULL, 
    energikilde VARCHAR(30) NOT NULL,
    CONSTRAINT pk_kraftverk PRIMARY KEY (kraftverk_id)
);


CREATE TABLE målinger (
    navn VARCHAR(30) NOT NULL,
    kraftverk_id VARCHAR(10) NOT NULL,
    kategori VARCHAR(15) CHECK (kategori in ('Empirisk', 'Forventet', 'Residual'))
    målt_verdi FLOAT(10) NOT NULL,
    er_gyldig BOOLEAN NOT NULL, 
    tidspunkt DATE NOT NULL,
    periode VARCHAR(20),
    usikkerhets_margin FLOAT(10) NOT NULL, 
    måleenhet VARCHAR(20) NOT NULL, 
    har_avvik BOOLEAN,
    avvik_verdi FLOAT(10),
    CONSTRAINT pk_målinger PRIMARY KEY (navn, kraftverk_id, kategori, tidspunkt)
    CONSTRAINT fk_målinger FOREIGN KEY (navn, kraftverk_id) 
        REFERENCES kraftverk(navn, id, kraftverk)
);



INSERT INTO kraftverk
VALUES 
        ('Alta Vannkraftverk', 'KRAFT-001', 'Nord', 'Vann'),
        ('Smøla Vindkraftverk', 'KRAFT-002', 'Sør', 'Vind');


INSERT INTO målinger 
VALUES
        ('Alta Vannkraftverk', 'KRAFT-001', 'Empirisk', '450.5', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '2.5', 'Mwh');

        ('Alta Vannkraftverk', 'KRAFT-001', 'Forventet', '600', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '2.5', 'Mwh')

        ('Alta Vannkraftverk', 'KRAFT-001', 'Residual', '-149.5', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '2.5', 'Mwh', 'True', '-149.5')

        ('Smøla Vindpark', 'KRAFT-002', 'Empirisk', '120', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '1.0', 'Mwh')

        ('Smøla Vindpark', 'KRAFT-002', 'Forventet', '120', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '1.0', 'Mwh')

        ('Smøla Vindpark', 'KRAFT-002', 'Residual', '0', 'True', 
         '2026-03-01T12:00:00Z', 'q1_2026', '1.0', 'Mwh', 'False', '0');

        
