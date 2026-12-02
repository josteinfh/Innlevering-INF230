
--Load data from the kraftverk.csv into kraftverk table
LOAD DATA LOCAL INFILE 'kraftverk.csv'
INTO TABLE kraftverk
-- Specifies charachter encoding to be used 
CHARACTER SET utf8mb4
--Specifies how data is organized in the .csv
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
-- ignore the attribute names when reading the data 
IGNORE 1 LINES
(navn, kraftverk_id, lokasjon, energikilde);

--Load data from målinger.csv to målinger table  
LOAD DATA LOCAL INFILE 'målinger.csv'
INTO TABLE målinger
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
-- ignore attributes when reading file
IGNORE 1 LINES
(
    navn, kraftverk_id, kategori, målt_verdi, er_gyldig,
    tidspunkt, periode, usikkerhets_margin, måleenhet,
    har_avvik, avvik_verdi
)
-- Conditions for attributes that may hold boolean or null values 
SET
-- er_gyldig may be either true or false 
    er_gyldig = IF(er_gyldig IN ('true', '1', 'TRUE'), TRUE, FALSE),
-- periode can be null
    periode = NULLIF(periode, ''),
-- har_avvik may be true, false or null
    har_avvik = CASE
        WHEN har_avvik IN ('true', '1', 'TRUE') THEN TRUE
        WHEN har_avvik IN ('false', '0', 'FALSE') THEN FALSE
        ELSE NULL
    END,
    avvik_verdi = NULLIF(avvik_verdi, '');