#!/usr/bin/env python3
"""Build the relational database from schema.sql and data/*.csv, run the six
competency-question SELECTs, and export the instance data as JSON-LD."""

import csv
import json
import sqlite3
from pathlib import Path

DIR = Path(__file__).resolve().parent
DB = DIR / "portfolio.db"
OUT = DIR / "instance_data.jsonld"

EX = "https://home.bawue.de/~horsch/teaching/inf230/"
ABOX = EX + "abox/"
CONTEXT = {
    "abox": ABOX,
    "ex": EX,
    "owl": "http://www.w3.org/2002/07/owl#",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}

TABLES = (
    "locations",
    "sensors",
    "value_records",
    "errors",
    "uncertainty_components",
    "ground_truth_targets",
    "sensor_values",
    "sensor_uncertainties",
)

QUERIES = (
    (
        "CQ1. Which physical error source is attributed to a given sensor error?",
        """
        SELECT s.label, vo.label, e.error_source
        FROM errors AS e
        JOIN sensor_values AS sv ON sv.value_id = e.value_id
        JOIN sensors AS s        ON s.sensor_id = sv.sensor_id
        JOIN value_records AS vo ON vo.value_id = e.error_value_id
        """,
    ),
    (
        "CQ2. What reference value is a given ground truth target calibrated against?",
        """
        SELECT gt.value_id, gv.label, l.location_name,
               rv.label, rv.value_quantity, rv.value_unit
        FROM ground_truth_targets AS gt
        JOIN value_records AS gv ON gv.value_id = gt.value_id
        JOIN locations AS l      ON l.location_id = gt.gtt_location_id
        JOIN value_records AS rv ON rv.value_id = gt.reference_value_id
        """,
    ),
    (
        "CQ3. What expanded uncertainty is reported for a given sensor error?",
        """
        SELECT s.label, vo.label, e.expanded_uncertainty
        FROM errors AS e
        JOIN sensor_values AS sv ON sv.value_id = e.value_id
        JOIN sensors AS s        ON s.sensor_id = sv.sensor_id
        JOIN value_records AS vo ON vo.value_id = e.error_value_id
        """,
    ),
    (
        "CQ4. Which sensor observations have an estimated error that exceeds "
        "their acceptance threshold?",
        """
        SELECT s.label, vo.label, ev.value_quantity, tv.value_quantity, vo.value_unit
        FROM errors AS e
        JOIN value_records AS ev ON ev.value_id = e.value_id
        JOIN value_records AS vo ON vo.value_id = e.error_value_id
        JOIN value_records AS tv ON tv.value_id = e.acceptance_threshold_id
        JOIN sensor_values AS sv ON sv.value_id = e.value_id
        JOIN sensors AS s        ON s.sensor_id = sv.sensor_id
        WHERE ev.value_quantity > tv.value_quantity
        """,
    ),
    (
        "CQ5. Which uncertainty components of a given sensor are classified "
        "as random noise?",
        """
        SELECT s.label, u.value_id, vr.label, vr.value_quantity, vr.value_unit
        FROM sensor_uncertainties AS su
        JOIN sensors AS s                ON s.sensor_id = su.sensor_id
        JOIN uncertainty_components AS u ON u.value_id = su.value_id
        JOIN value_records AS vr         ON vr.value_id = u.value_id
        WHERE u.component_type = 'RandomNoise'
        """,
    ),
    (
        "CQ6. Which uncertainty components of a given sensor are classified "
        "as transmission artifacts?",
        """
        SELECT s.label, u.value_id, vr.label, vr.value_quantity, vr.value_unit
        FROM sensor_uncertainties AS su
        JOIN sensors AS s                ON s.sensor_id = su.sensor_id
        JOIN uncertainty_components AS u ON u.value_id = su.value_id
        JOIN value_records AS vr         ON vr.value_id = u.value_id
        WHERE u.component_type = 'TransmissionArtifact'
        """,
    ),
)


def ref(individual_id):
    return {"@id": f"abox:{individual_id}"}


def typed(value, datatype):
    return {"@type": datatype, "@value": str(value)}


def number(value):
    text = f"{float(value):.4f}".rstrip("0")
    return text + "0" if text.endswith(".") else text


def node(nodes, individual_id, cls):
    key = f"abox:{individual_id}"
    if key not in nodes:
        nodes[key] = {"@id": key, "@type": [f"ex:{cls}", "owl:NamedIndividual"]}
    return nodes[key]


def load(conn):
    conn.executescript((DIR / "schema.sql").read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON")
    with conn:
        for table in TABLES:
            with (DIR / "data" / f"{table}.csv").open(
                encoding="utf-8-sig", newline=""
            ) as fh:
                header, *rows = list(csv.reader(fh))
            marks = ", ".join("?" for _ in header)
            columns = ", ".join(f'"{column}"' for column in header)
            conn.executemany(
                f'INSERT INTO "{table}" ({columns}) VALUES ({marks})', rows
            )
            print(f"{table:24s} {len(rows):3d} rows")
    violations = conn.execute("PRAGMA foreign_key_check").fetchall()
    if violations:
        raise SystemExit(f"foreign-key violations: {violations}")


def run_queries(conn):
    for question, sql in QUERIES:
        cursor = conn.execute(sql)
        columns = [description[0] for description in cursor.description]
        print(f"\n{question}")
        print("  " + " | ".join(columns))
        for row in cursor:
            print("  " + " | ".join(str(value) for value in row))


def build_abox(conn):
    nodes = {}

    for location_id, code, name in conn.execute(
        "SELECT location_id, location_code, location_name FROM locations"
    ):
        n = node(nodes, location_id, "Location")
        n["rdfs:label"] = name
        n["ex:locationID"] = code
        n["ex:locationName"] = name

    for sensor_id, model, label in conn.execute(
        "SELECT sensor_id, sensor_model, label FROM sensors"
    ):
        n = node(nodes, sensor_id, "Sensor")
        n["rdfs:label"] = label
        n["ex:sensorModel"] = model

    for row in conn.execute(
        """
        SELECT v.value_id, v.label, v.value_quantity, v.value_unit,
               v.coverage_factor, v.location_id,
               CASE
                   WHEN e.value_id IS NOT NULL THEN 'Error'
                   WHEN uc.component_type IS NOT NULL THEN uc.component_type
                   WHEN g.value_id IS NOT NULL THEN 'GroundTruthTarget'
                   ELSE 'Value'
               END AS cls
        FROM value_records AS v
        LEFT JOIN errors AS e ON e.value_id = v.value_id
        LEFT JOIN uncertainty_components AS uc ON uc.value_id = v.value_id
        LEFT JOIN ground_truth_targets AS g ON g.value_id = v.value_id
        """
    ):
        value_id, label, quantity, unit, coverage, location_id, cls = row
        n = node(nodes, value_id, cls)
        n["rdfs:label"] = label
        n["ex:valueQuantity"] = typed(number(quantity), "xsd:decimal")
        n["ex:valueUnit"] = unit
        n["ex:coverageFactor"] = typed(number(coverage), "xsd:float")
        n["ex:valueLocation"] = ref(location_id)

    for value_id, error_value_id, threshold_id, expanded, source in conn.execute(
        "SELECT value_id, error_value_id, acceptance_threshold_id, "
        "expanded_uncertainty, error_source FROM errors"
    ):
        n = node(nodes, value_id, "Error")
        n["ex:errorValue"] = ref(error_value_id)
        n["ex:acceptanceThreshold"] = ref(threshold_id)
        n["ex:expandedUncertainty"] = typed(number(expanded), "xsd:float")
        n["ex:errorSource"] = source

    for value_id, uncertainty_value_id in conn.execute(
        "SELECT value_id, uncertainty_value_id FROM uncertainty_components"
    ):
        nodes[f"abox:{value_id}"]["ex:uncertaintyValue"] = ref(uncertainty_value_id)

    for value_id, location_id, reference_id in conn.execute(
        "SELECT value_id, gtt_location_id, reference_value_id FROM ground_truth_targets"
    ):
        n = nodes[f"abox:{value_id}"]
        n["ex:gttLocation"] = ref(location_id)
        n["ex:referenceValue"] = ref(reference_id)
        n["ex:gttName"] = n["rdfs:label"]

    for value_id, sensor_id in conn.execute(
        "SELECT value_id, sensor_id FROM sensor_values"
    ):
        nodes[f"abox:{sensor_id}"].setdefault("ex:values", []).append(ref(value_id))

    for value_id, sensor_id in conn.execute(
        "SELECT value_id, sensor_id FROM sensor_uncertainties"
    ):
        nodes[f"abox:{sensor_id}"].setdefault("ex:uncertainties", []).append(
            ref(value_id)
        )

    for n in nodes.values():
        for key in ("ex:values", "ex:uncertainties"):
            if key in n:
                n[key].sort(key=lambda item: item["@id"])

    return {
        "@context": CONTEXT,
        "@graph": sorted(nodes.values(), key=lambda n: n["@id"]),
    }


def main():
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        load(conn)
        run_queries(conn)
        doc = build_abox(conn)
    finally:
        conn.close()

    OUT.write_text(
        json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"\nindividuals: {len(doc['@graph'])}")
    print(f"JSON-LD: {OUT}")


if __name__ == "__main__":
    main()
