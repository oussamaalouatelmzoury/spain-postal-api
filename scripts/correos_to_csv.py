import csv
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(\d{5}):(\S.*)$")      # ¿por qué \S después de los dos puntos?
TYPE = re.compile(r"^(.*),(\S[^,]*)$")      # ¿qué separa y qué deja fuera?

def fix_article(name: str) -> str:
    """'Hospitalet de Llobregat,l'' -> "l'Hospitalet de Llobregat"."""
    if "," not in name:
        return name

    base, article = name.rsplit(",", 1)
    base = base.strip()
    article = article.strip()

    if article.endswith("'"):
        return f"{article}{base}"

    return f"{article} {base}"

def load_cities(path: Path) -> dict[str, str]:
    """'460Valencia' -> {'460': 'Valencia'}"""
    cities = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            prefix = line[:3]
            name = line[3:]
            cities[prefix] = fix_article(name)
    return cities


def parse_line(line: str) -> tuple[str, str, str | None] | None:
    line = line.strip()

    m = LINE.match(line)

    if m is None:
        return None

    postal_code, rest = m.group(1), m.group(2)

    m = TYPE.match(rest)
    if m:
        name, street_type = m.group(1), m.group(2)
    else:
        name, street_type = rest, None

    return postal_code, fix_article(name), street_type


def main(src: str, out: str) -> None:
    src_dir = Path(src)
    cities = load_cities(src_dir / "codciu.txt")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["postal_code", "name", "street_type", "kind", "city"])
        for file in sorted(src_dir.glob("*codpos.txt")):
            prefix = file.name[:3]
            if prefix.startswith("AD"):
                continue
            kind = "locality" if prefix[2] == "x" else "street"
            city = cities.get(prefix, "")
            with file.open(encoding="utf-8") as fh:
                for line in fh:
                    parsed = parse_line(line)
                    if parsed is None:
                        continue
                    postal_code, name, street_type = parsed
                    w.writerow([postal_code, name, street_type or "", kind, city])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])