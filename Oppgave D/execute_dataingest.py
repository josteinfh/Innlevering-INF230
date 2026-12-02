from pathlib import Path
import mysql.connector


#specify file paths for the .csv files with our data
#Establishes project directory as base directory
BASE_DIR = Path(__file__).resolve().parent
kraftverk_csv = (BASE_DIR / "kraftverk.csv").as_posix()
maalinger_csv = (BASE_DIR / "målinger.csv").as_posix()

#Sql script specifies how to load data from kraftverk into the database
load_kraftverk_sql = f"""
--Load data from the kraftverk.csv into kraftverk table
LOAD DATA LOCAL INFILE '{kraftverk_csv}'
INTO TABLE kraftverk
-- Specifies charachter encoding to be used 
CHARACTER SET utf8mb4
--Specifies how data is organized in the .csv
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
-- ignore the attribute names when reading the data 
IGNORE 1 LINES
(navn, kraftverk_id, lokasjon, energikilde);
"""

#Sql script that specifies how to load data from målinger.csv into the database
load_maalinger_sql = f"""
--Load data from målinger.csv to målinger table  
LOAD DATA LOCAL INFILE '{maalinger_csv}'
INTO TABLE målinger
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\\n'
-- ignore attributes when reading file
IGNORE 1 LINES
(
    navn, kraftverk_id, kategori, målt_verdi, @er_gyldig,
    tidspunkt, @periode, usikkerhets_margin, måleenhet,
    @har_avvik, @avvik_verdi
)
-- Conditions for attributes that may hold boolean or null values 
SET
-- er_gyldig may be either true or false 
    er_gyldig = IF(LOWER(TRIM(@er_gyldig)) IN ('true', '1'), TRUE, FALSE),
-- periode can be null
    periode = NULLIF(TRIM(@periode), ''),
-- har_avvik may be true, false or null
    har_avvik = CASE
        WHEN LOWER(TRIM(@har_avvik)) IN ('true', '1') THEN TRUE
        WHEN LOWER(TRIM(@har_avvik)) IN ('false', '0') THEN FALSE
        ELSE NULL
    END,
    avvik_verdi = NULLIF(TRIM(@avvik_verdi), '');
"""

# conn creates connection to mysql and target database
conn = mysql.connector.connect(
    host="localhost",
    user="username",
    password="password",
    database="database",
    allow_local_infile=True,
)
# cursor.execute() runs the sql script for reading the .csv files and 
# inserts them into the database
cursor = None
try:
    cursor = conn.cursor()

    cursor.execute(load_kraftverk_sql)
    print(f"kraftverk: {cursor.rowcount} rows affected")

    cursor.execute(load_maalinger_sql)
    print(f"målinger: {cursor.rowcount} rows affected")

    conn.commit()
finally:
    if cursor is not None:
        cursor.close()
    conn.close()