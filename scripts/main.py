"""Orquestrador: coleta dados, gera todos os SVGs (dark e light) e o README.

    python scripts/main.py            # busca dados no GitHub e gera tudo
    python scripts/main.py --offline  # reaproveita data/cache.json e data/avatar.png
    python scripts/main.py --static   # gera sem animacoes (util para capturas)
    python scripts/main.py --validate # apenas valida os SVGs ja gerados

Falhas temporarias da API nao apagam nada: o script volta para o ultimo
cache valido; sem cache, encerra com erro antes de tocar nos arquivos.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import generate_about  # noqa: E402
import generate_footer  # noqa: E402
import generate_hero  # noqa: E402
import generate_projects  # noqa: E402
import generate_stack  # noqa: E402
import generate_stats  # noqa: E402
import generate_streak  # noqa: E402
import i18n  # noqa: E402
import pixel_portrait  # noqa: E402
from svgkit import THEMES, Anim  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = ROOT / "data" / "cache.json"
AVATAR = ROOT / "data" / "avatar.png"


def log(msg: str) -> None:
    print(f"[profile] {msg}", flush=True)


def write_if_changed(path: Path, content: str | bytes) -> bool:
    data = content.encode("utf-8") if isinstance(content, str) else content
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def load_data(config: dict, offline: bool) -> dict:
    cached = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else None
    if offline:
        if not cached:
            raise SystemExit("modo offline sem data/cache.json")
        return cached
    try:
        import github_api

        data = github_api.fetch(config)
        client = data.pop("_client")
        try:
            write_if_changed(AVATAR, client.download(data["profile"]["avatar_url"]))
        except Exception as e:  # avatar antigo continua valendo
            log(f"aviso: avatar nao atualizado ({type(e).__name__}); mantendo o anterior")
        write_if_changed(CACHE, json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        log("dados atualizados pela API do GitHub")
        return data
    except Exception as e:
        if cached:
            log(f"aviso: API indisponivel ({e}); usando o ultimo cache valido")
            return cached
        raise SystemExit(f"falha ao buscar dados e nao ha cache: {e}")


def build_assets(config: dict, data: dict, static: bool, assets: Path) -> list[dict]:
    anim = Anim(enabled=not static)
    pcfg = config.get("portrait", {})
    if not AVATAR.exists():
        raise SystemExit("data/avatar.png ausente: rode uma vez com acesso a rede")
    matrix = pixel_portrait.build_matrix(
        AVATAR,
        grid=int(pcfg.get("grid", 44)),
        levels=int(pcfg.get("levels", 6)),
        zoom=float(pcfg.get("zoom", 1.0)),
        offset_x=float(pcfg.get("offset_x", 0)),
        offset_y=float(pcfg.get("offset_y", 0)),
        contrast=float(pcfg.get("contrast", 1.15)),
        dither=float(pcfg.get("dither", 0.25)),
        gamma=float(pcfg.get("gamma", 1.7)),
    )
    projects = data.get("projects", [])[: int(config.get("projects", {}).get("limit", 4))]
    links = generate_footer.connect_items(config, data)
    changed = 0
    for name, theme in THEMES.items():
        out = assets / name
        files = {
            "hero.svg": generate_hero.generate(theme, config, data, matrix, anim),
            "about.svg": generate_about.generate(theme, config, data, anim),
            "stack.svg": generate_stack.generate(theme, config, data, anim),
            "stats.svg": generate_stats.generate_stats(theme, config, data, anim),
            "languages.svg": generate_stats.generate_languages(theme, config, data, anim),
            "streak.svg": generate_streak.generate(theme, config, data, anim),
            "connect.svg": generate_footer.generate_header(theme, "connect", "git remote -v"),
            "footer.svg": generate_footer.generate(theme, config, data, anim),
        }
        if projects:
            files["projects/_header.svg"] = generate_footer.generate_header(theme, "projects", "gh repo list --pinned")
        for i, project in enumerate(projects):
            files[f"projects/{generate_projects.slug(project['name'])}.svg"] = generate_projects.generate(theme, project, i, anim, config["_t"])
        for item in links:
            files[f"connect/{item['key']}.svg"] = generate_footer.generate_chip(theme, item)
        for rel, svg in files.items():
            changed += write_if_changed(out / rel, svg)
        # remove cards de projetos/links que sairam da configuracao
        for sub in ("projects", "connect"):
            for old in (out / sub).glob("*.svg"):
                if f"{sub}/{old.name}" not in files:
                    old.unlink()
                    changed += 1
    log(f"[{config['_lang']}] {changed} arquivo(s) de assets alterado(s)")
    return projects


def picture(prefix: str, rel: str, alt: str, width: str | None = None, height: str | None = None) -> str:
    size = (f' width="{width}"' if width else "") + (f' height="{height}"' if height else "")
    return (
        "<picture>"
        f'<source media="(prefers-color-scheme: dark)" srcset="{prefix}dark/{rel}">'
        f'<source media="(prefers-color-scheme: light)" srcset="{prefix}light/{rel}">'
        f'<img src="{prefix}dark/{rel}" alt="{escape(alt, quote=True)}"{size}>'
        "</picture>"
    )


def build_readme(config: dict, data: dict, projects: list[dict], langs: list[str]) -> str:
    profile, cal, stats, t = config["profile"], data["calendar"], data["stats"], config["_t"]
    lang, default = config["_lang"], langs[0]
    prefix = i18n.asset_prefix(lang, default)

    def pic(rel, alt, width=None, height=None):
        return picture(prefix, rel, alt, width, height)

    links = generate_footer.connect_items(config, data)
    about_alt = "about — " + "; ".join(f'{i["type"]}: {i["text"]}' for i in config.get("about", []))
    stack_alt = "stack — " + ", ".join(i["name"] for g in config.get("stack", []) for i in g["items"])
    shares = generate_stats.language_shares(data.get("languages", []), others=t["others"])
    langs_alt = "languages — " + ", ".join(f"{name} {pct:.1f}%" for name, pct, _ in shares)
    streak_alt = t["streak_alt"].format(total=cal["total"], current=cal["current_streak"], longest=cal["longest_streak"])
    L = [f"<!-- {t['generated']} -->", '<div align="center">', ""]
    if len(langs) > 1:
        # seletor de idioma: o atual em negrito, os demais como link
        L.append(
            "<sub>"
            + " · ".join(
                f"<b>{i18n.STRINGS[x]['name']}</b>" if x == lang else f'<a href="{i18n.readme_name(x, default)}">{i18n.STRINGS[x]["name"]}</a>'
                for x in langs
            )
            + "</sub>"
        )
        L.append("")
    L += [
        pic("hero.svg", f"{profile['name']} — {profile.get('role', '')}. {profile.get('bio', '')}", "100%"),
        "",
        pic("about.svg", about_alt, "100%"),
        "",
        pic("stack.svg", stack_alt, "100%"),
        "",
        pic("stats.svg", t["stats_alt"].format(**stats), "49%") + "\n" + pic("languages.svg", langs_alt, "49%"),
        "",
        pic("streak.svg", streak_alt, "100%"),
        "",
    ]
    if projects:
        L.append(pic("projects/_header.svg", "projects", "100%"))
        L.append("")
        cards = []
        for p in projects:
            rel = f"projects/{generate_projects.slug(p['name'])}.svg"
            cards.append(f'<a href="{escape(p["url"], quote=True)}">{pic(rel, p["name"] + " — " + p["description"], "49%")}</a>')
        for i in range(0, len(cards), 2):
            L.append("\n".join(cards[i : i + 2]))
            L.append("")
    L.append(pic("connect.svg", "connect", "100%"))
    L.append("")
    L.append(
        "\n".join(
            f'<a href="{escape(item["url"], quote=True)}">{pic("connect/" + item["key"] + ".svg", item["label"], height="38")}</a>'
            for item in links
        )
    )
    L.append("")
    L.append(pic("footer.svg", "$ git push origin main — [■■■■■■■■■■■■■■■■■■■■] 100%", "100%"))
    L.append("")
    L.append("</div>")
    return "\n".join(L) + "\n"


def validate() -> int:
    """Checa XML bem-formado e as restricoes do README do GitHub."""
    problems, total = [], 0
    files = sorted(ASSETS.rglob("*.svg"))
    for path in files:
        raw = path.read_text(encoding="utf-8")
        total += len(raw.encode("utf-8"))
        rel = path.relative_to(ROOT).as_posix()
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as e:
            problems.append(f"{rel}: XML invalido ({e})")
            continue
        if not root.tag.endswith("svg") or "viewBox" not in root.attrib:
            problems.append(f"{rel}: raiz sem <svg viewBox>")
        ids = set()
        for el in root.iter():
            tag = el.tag.split("}")[-1]
            if tag in ("script", "foreignObject", "iframe", "image", "style", "link"):
                problems.append(f"{rel}: elemento proibido <{tag}>")
            if el.attrib.get("id"):
                ids.add(el.attrib["id"])
            for key, value in el.attrib.items():
                if key.lower().startswith("on"):
                    problems.append(f"{rel}: handler {key}")
                if "href" in key and not value.startswith("#"):
                    problems.append(f"{rel}: referencia externa {value[:40]}")
        for ref in set(__import__("re").findall(r"url\(#([^)]+)\)", raw)):
            if ref not in ids:
                problems.append(f"{rel}: url(#{ref}) sem definicao")
        if "http://" in raw.replace("http://www.w3.org/2000/svg", "") or "https://" in raw:
            problems.append(f"{rel}: URL externa embutida")
        log(f"ok {rel:44} {len(raw) / 1024:6.1f} KB  {raw.count('<animate'):3d} animacoes")
    for p in problems:
        log("ERRO " + p)
    log(f"{len(files)} SVGs, {total / 1024:.0f} KB no total, {len(problems)} problema(s)")
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()
    if args.validate:
        return validate()
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    data = load_data(config, args.offline)
    langs = i18n.locales(config)
    for lang in langs:
        cfg = i18n.localize(config, lang)
        projects = build_assets(cfg, data, args.static, ROOT / i18n.asset_prefix(lang, langs[0]))
        name = i18n.readme_name(lang, langs[0])
        if write_if_changed(ROOT / name, build_readme(cfg, data, projects, langs)):
            log(f"{name} atualizado")
    return validate()


if __name__ == "__main__":
    sys.exit(main())
