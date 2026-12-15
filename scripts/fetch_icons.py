"""Ferramenta de manutencao: baixa icones do Simple Icons (CC0) para icons.json.

Rode apenas ao adicionar uma tecnologia nova ao config.json:

    python scripts/fetch_icons.py react vuedotjs docker
    python scripts/fetch_icons.py claude@13.21.0   # icone que so existe em outra versao

Os vetores ficam versionados no repositorio; a geracao diaria nao depende
de nenhum servidor externo para desenhar os icones.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import requests

VERSION = "11.15.0"
CDN = "https://cdn.jsdelivr.net/npm/simple-icons@{version}"
OUT = Path(__file__).with_name("icons.json")
_catalogs: dict = {}


def catalog(version: str) -> dict:
    """slug -> metadados (titulo, cor) do catalogo daquela versao."""
    if version not in _catalogs:
        data = requests.get(CDN.format(version=version) + "/_data/simple-icons.json", timeout=30).json()
        entries = data["icons"] if isinstance(data, dict) else data
        by_slug = {}
        for entry in entries:
            s = entry.get("slug") or re.sub(
                r"[^a-z0-9]", "", entry["title"].lower().replace("+", "plus").replace(".", "dot").replace("&", "and")
            )
            by_slug[s] = entry
        _catalogs[version] = by_slug
    return _catalogs[version]


def main(slugs: list[str]) -> int:
    icons = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    missing = []
    for spec in slugs:
        slug, _, version = spec.partition("@")
        version = version or VERSION
        r = requests.get(CDN.format(version=version) + f"/icons/{slug}.svg", timeout=30)
        m = re.search(r'<path d="([^"]+)"', r.text) if r.ok else None
        if not m:
            missing.append(slug)
            continue
        meta = catalog(version).get(slug, {})
        icons[slug] = {"title": meta.get("title", slug), "hex": meta.get("hex", "8B949E"), "path": m.group(1)}
        print(f"ok  {slug:16} #{icons[slug]['hex']}")
    OUT.write_text(json.dumps(icons, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if missing:
        print("nao encontrados:", ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
