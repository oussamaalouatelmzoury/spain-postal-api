"""One-off: convert the legacy MySQL dumps (2019 Node.js version) into clean CSVs.

Usage: python scripts/mysql_dump_to_csv.py <dump_dir> data

Fixes found while migrating:
- `poblacion.lat` / `poblacion.lon` were swapped in the original data.
"""

import csv
import re
import sys
from pathlib import Path

TUPLE = re.compile(r"\((.*?)\)(?=,\(|;)", re.DOTALL)
FIELD = re.compile(r"'((?:[^'\\]|\\.)*)'|([^,]+)")


def rows(sql: str):
    for stmt in re.findall(r"INSERT INTO `\w+` VALUES (.*?;)", sql, re.DOTALL):
        for t in TUPLE.findall(stmt):
            yield [
                (q.replace("\\'", "'") if q or raw == "" else raw).strip()
                for q, raw in FIELD.findall(t)
            ]


def main(dump_dir: str, out_dir: str) -> None:
    d, o = Path(dump_dir), Path(out_dir)
    seen = set()

    with open(o / "provinces.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["province_id", "name"])
        for r in rows((d / "postal_provincia.sql").read_text("utf-8")):
            if r[0] not in seen:
                seen.add(r[0])
                w.writerow([int(r[0]), r[1]])

    with open(o / "towns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["province_id", "town_id", "name", "ine_code", "lat", "lon"])
        for town_id, prov, name, ine, a, b in rows((d / "postal_poblacion.sql").read_text("utf-8")):
            # original columns are swapped: `lat` holds longitude and `lon` holds latitude
            w.writerow([int(prov), int(town_id), name, ine.zfill(11), float(b), float(a)])

    with open(o / "postal_codes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["postal_code", "province_id", "town_id"])
        for code, town_id, prov in rows((d / "postal_codigopostal.sql").read_text("utf-8")):
            w.writerow([code.zfill(5), int(prov), int(town_id)])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
