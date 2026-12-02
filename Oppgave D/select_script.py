from datetime import date, datetime
import json
import os
from pathlib import Path
import mysql.connector

OUTPUT_PATH = Path("energi_abox.jsonld")

ONTOLOGY_IRI = "https://www.oppgaveB_ontology.com/"
DATA_IRI = "https://www.oppgaveB_ontology.com/data/"

ENERGIKILDE_CLASS = {
    "vann": "Vann",
    "vind": "Vind",
}

KRAFTVERK_SUBCLASS = {
    "vann": "Vannkraftverk",
    "vind": "Vindkraftverk",
}

LOKASJON_CLASS = {
    "nord": "Nord",
    "sør": "Sør",
    "sor": "Sør",
}

KATEGORI_CLASS = {
    "empirisk": "empirisk_måling",
    "forventet": "forventet_måling",
    "residual": "residual_måling",
}

MAALEENHET_CLASS = {
    "wh": "Wattime",
    "kwh": "Kilowattime",
    "mwh": "Megawattime",
    "gwh": "GigaWattime",
    "twh": "TeraWattime",
}

CONTEXT = {
    "@vocab": ONTOLOGY_IRI,
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "har_måling": {"@type": "@id"},
    "har_lokasjon": {"@type": "@id"},
    "har_energikilde": {"@type": "@id"},
    "tilhører_kraftverk": {"@type": "@id"},
    "måles_med": {"@type": "@id"},
    "har_forventet_måling": {"@type": "@id"},
    "har_empirisk_måling": {"@type": "@id"},
    "har_residual_måling": {"@type": "@id"},
    "har_tidsperiode": {"@type": "@id"},
    "målt_verdi": {"@type": "xsd:decimal"},
    "er_gyldig": {"@type": "xsd:boolean"},
    "har_avvik": {"@type": "xsd:boolean"},
    "avvik_verdi": {"@type": "xsd:decimal"},
    "tidspunkt": {"@type": "xsd:dateTime"},
    "usikkerhets_margin": {"@type": "xsd:decimal"},
}

# Auxiliary functions designed to clean boolean values, dates and invalid charachters from 
# the data 
def to_bool(val) -> bool | None:
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    s = str(val).strip().lower()
    if s in {"true", "t", "1", "yes"}:
        return True
    if s in {"false", "f", "0", "no"}:
        return False
    return None


def to_datetime_str(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, date):
        return f"{val.isoformat()}T00:00:00"
    s = str(val).strip()
    if not s:
        return None
    return s if "T" in s else f"{s}T00:00:00"


def slugify(val: str) -> str:
    return (
        val.strip()
        .lower()
        .replace("ø", "o")
        .replace("å", "a")
        .replace("æ", "ae")
        .replace(" ", "_")
    )

# build_abox is a function defines graph as a list of dictionaries
# and seen_ids as a set of strings, using these to build a knowledge graph 
# and output this as a dictionary 
def build_abox(conn) -> dict:
    graph: list[dict] = []
    seen_ids: set[str] = set()

# add node takes in dictionaries as arguments and appends valid entries into the graph lst 
    def add_node(node: dict) -> None:
        node_id = node["@id"]
        #selects the relevant value from the dictionary if it exists
        cleaned = {k: v for k, v in node.items() if v is not None}
        # appends already seen ids into the seen_ids set, so it doesn't append 
        # the same information twice int the knowledge graph 
        if node_id not in seen_ids:
            seen_ids.add(node_id)
            graph.append(cleaned)

    cursor = conn.cursor()
    try:
        #Query kraftverk and build Kraftverk, Lokasjon, and Energikilde individuals
        cursor.execute(
            """
            SELECT navn, kraftverk_id, lokasjon, energikilde
            FROM kraftverk
            ORDER BY kraftverk_id
            """
        )
        maalinger_by_kraftverk: dict[str, list[str]] = {}

        for _navn, kraftverk_id, lokasjon, energikilde in cursor.fetchall():
            kv_key = str(kraftverk_id).strip()
            kv_id = f"{DATA_IRI}kraftverk/{kv_key}"
            ek_key = str(energikilde).strip().lower()
            lok_key = str(lokasjon).strip().lower()

            ek_class = ENERGIKILDE_CLASS.get(ek_key, "Energikilde")
            kv_class = KRAFTVERK_SUBCLASS.get(ek_key, "Kraftverk")
            lok_class = LOKASJON_CLASS.get(lok_key, "Lokasjon")

            ek_iri = f"{DATA_IRI}energikilde/{slugify(str(energikilde))}"
            lok_iri = f"{DATA_IRI}lokasjon/{slugify(str(lokasjon))}"

            add_node({"@id": ek_iri, "@type": ek_class})
            add_node({"@id": lok_iri, "@type": lok_class})

            kv_node = {
                "@id": kv_id,
                "@type": kv_class,
                "har_lokasjon": lok_iri,
                "har_energikilde": ek_iri,
            }
            add_node(kv_node)
            maalinger_by_kraftverk.setdefault(kv_key, [])

        # Query målinger and build Måling, Måleenhet, and Tidsperiode individuals
        cursor.execute(
            """
            SELECT
                navn, kraftverk_id, kategori, målt_verdi, er_gyldig,
                tidspunkt, periode, usikkerhets_margin, måleenhet,
                har_avvik, avvik_verdi
            FROM målinger
            ORDER BY kraftverk_id, tidspunkt, kategori
            """
        )

        for row in cursor.fetchall():
            (
                _navn,
                kraftverk_id,
                kategori,
                malt_verdi,
                er_gyldig,
                tidspunkt,
                periode,
                usikkerhets_margin,
                maleenhet,
                har_avvik,
                avvik_verdi,
            ) = row

            kv_key = str(kraftverk_id).strip()
            kat_key = str(kategori).strip().lower()
            types: list[str] = [KATEGORI_CLASS.get(kat_key, "Måling")]

            avvik_num = float(avvik_verdi) if avvik_verdi is not None else None
            if kat_key == "residual" and avvik_num is not None:
                if avvik_num < 0:
                    types.append("negativt_avvik_residual")
                elif avvik_num > 0:
                    types.append("positivt_avvik_residual")

            unit_key = str(maleenhet).strip().lower()
            unit_class = MAALEENHET_CLASS.get(unit_key, "Måleenhet")
            unit_iri = f"{DATA_IRI}maaleenhet/{slugify(str(maleenhet))}"
            add_node({"@id": unit_iri, "@type": unit_class})

            periode_iri = None
            if periode and str(periode).strip():
                periode_iri = f"{DATA_IRI}tidsperiode/{slugify(str(periode))}"
                add_node({"@id": periode_iri, "@type": "Tidsperiode"})

            kv_iri = f"{DATA_IRI}kraftverk/{kv_key}"
            ts_str = to_datetime_str(tidspunkt) or str(tidspunkt).strip()
            maaling_iri = (
                f"{DATA_IRI}maaling/{kv_key}/{ts_str}/{slugify(str(kategori))}"
            )

            maaling_node = {
                "@id": maaling_iri,
                "@type": types[0] if len(types) == 1 else types,
                "tilhører_kraftverk": kv_iri,
                "måles_med": unit_iri,
                "har_tidsperiode": periode_iri,
                "målt_verdi": float(malt_verdi) if malt_verdi is not None else None,
                "er_gyldig": to_bool(er_gyldig),
                "tidspunkt": ts_str if tidspunkt is not None else None,
                "usikkerhets_margin": (
                    float(usikkerhets_margin)
                    if usikkerhets_margin is not None
                    else None
                ),
                "har_avvik": to_bool(har_avvik),
                "avvik_verdi": avvik_num,
            }
            add_node(maaling_node)
            maalinger_by_kraftverk.setdefault(kv_key, []).append(maaling_iri)
    finally:
        cursor.close()

    # Link each Kraftverk to its Måling individuals via har_måling
    for node in graph:
        if node["@id"].startswith(f"{DATA_IRI}kraftverk/"):
            kv_code = node["@id"].rsplit("/", 1)[-1]
            linked = maalinger_by_kraftverk.get(kv_code, [])
            if linked:
                node["har_måling"] = linked

    return {
        "@context": CONTEXT,
        "@graph": graph,
    }


def main(output_path: Path = OUTPUT_PATH) -> None:
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "username"),
        password=os.getenv("DB_PASSWORD", "password"),
        database=os.getenv("DB_NAME", "database"),
    )
    try:
        abox = build_abox(conn)
    finally:
        conn.close()

    output_path.write_text(
        json.dumps(abox, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(abox['@graph'])} ABox nodes to {output_path}")


if __name__ == "__main__":
    main()