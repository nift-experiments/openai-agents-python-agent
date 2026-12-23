#!/usr/bin/env python3
"""Incremental documentation preparation for the Python Agents SDK Nift migration."""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import siteconfig as cfg
from mdrender import (dedupe_ids, extract_plain_text, markdown_to_html, process_headings,
                      rewrite_html_links, source_to_route, split_frontmatter)

GEN = cfg.GENERATED
STATE = GEN / "state"
ROUTES_DIR = GEN / "data" / "routes"
API_DIR = GEN / "api"
BODIES_DIR = GEN / "bodies"
SITE_DIR = GEN / "site"
SEARCH_DIR = GEN / "search"
TRACKED = ROOT / ".nift" / "tracked.json"
MANIFEST_PATH = STATE / "manifest.json"
API_CURRENT = STATE / "api-current.json"
CROSSREF_RE = re.compile(r"\[([^\]]+)\]\[([A-Za-z_][\w.]*)\]")
H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


RENDERER_VERSION = sha256_file(ROOT / "scripts" / "mdrender.py")[:16]


def write_if_changed(path: Path, text: str) -> bool:
    data = text.encode("utf-8")
    if path.exists():
        try:
            if path.read_bytes() == data:
                return False
        except OSError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return True


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, obj) -> bool:
    return write_if_changed(path, json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def run_cmd(args, timeout=None):
    t0 = time.perf_counter()
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        sys.stderr.write(f"command failed: {' '.join(map(str,args))}\n{proc.stdout[-2000:]}\n{proc.stderr[-4000:]}\n")
        raise SystemExit(proc.returncode)
    return round(time.perf_counter() - t0, 3), proc.stdout, proc.stderr


def api_source_hash() -> str:
    h = hashlib.sha256()
    files = sorted((cfg.SRC_ROOT / "agents").rglob("*.py")) + sorted((cfg.DOCS_ROOT / "ref").rglob("*.md"))
    for p in files:
        h.update(p.relative_to(cfg.UPSTREAM).as_posix().encode())
        h.update(sha256_file(p).encode())
    h.update(sha256_file(ROOT / "scripts" / "extract_api.py").encode())
    return h.hexdigest()


def phase_api(manifest: dict, force: bool = False) -> dict:
    sh = api_source_hash()
    prev = manifest.get("api_source_hash")
    outputs_present = API_CURRENT.exists() and (GEN / "api" / "pages").exists()
    result = {"changed": False, "seconds": 0.0}
    if force or prev != sh or not outputs_present:
        sec, out, err = run_cmd([sys.executable, "scripts/extract_api.py", *(["--force"] if force else [])], timeout=300)
        result = {"changed": True, "seconds": sec}
        try:
            result["extract"] = json.loads(out.strip().splitlines()[-1])
        except Exception:
            pass
        manifest["api_source_hash"] = sh
    result["api_files"] = len(load_json(API_CURRENT, {}))
    return result


def page_name_for_route(route: str) -> str:
    r = route.strip("/")
    return "index" if not r else r + "/index"


def canonical_url(route: str) -> str:
    return cfg.SITE_ORIGIN.rstrip("/") + cfg.BASE + route


def build_translations(route_rel: str, locale: str) -> list[dict]:
    if route_rel == "404":
        return []
    out = []
    for loc in cfg.LOCALES:
        if loc == locale:
            continue
        label = cfg.LOCALE_LABELS[loc]
        prefix = cfg.BASE + ("" if loc == "en" else "/" + loc)
        href = prefix + ("/" + route_rel.lstrip("/") if route_rel else "/")
        if not href.endswith("/"):
            href += "/"
        out.append({"lang": loc, "label": label, "href": href})
    return out


def parse_nav():
    import yaml
    class _Loader(yaml.SafeLoader):
        pass
    _Loader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)
    data = yaml.load((cfg.UPSTREAM / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_Loader)
    navs_by_locale = {}
    plugins = data.get("plugins") or []
    for p in plugins:
        if isinstance(p, dict) and "i18n" in p:
            conf = p["i18n"] or {}
            for lang in conf.get("languages") or []:
                navs_by_locale[lang.get("locale", "en")] = lang.get("nav") or []
    en_nav = navs_by_locale.get("en", [])
    title_cache = {}

    def page_title(rel_md: str, locale: str) -> str:
        key = (locale, rel_md)
        if key in title_cache:
            return title_cache[key]
        rel = rel_md
        if locale != "en":
            rel = locale + "/" + rel
        fp = cfg.DOCS_ROOT / rel
        title = None
        if fp.exists():
            text = fp.read_text(encoding="utf-8", errors="replace")
            meta, body = split_frontmatter(text)
            if isinstance(meta, dict) and meta.get("title"):
                title = str(meta["title"])
            else:
                for line in body.splitlines():
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
        if not title:
            title = rel_md.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ").title()
        title_cache[key] = title
        return title

    def to_href(path: str, locale: str) -> str:
        route = source_to_route(path, strip_locale=True)
        prefix = cfg.BASE + ("" if locale == "en" else "/" + locale)
        if route == "/":
            return prefix + "/"
        return prefix + route

    def flatten_for(locale: str):
        base_nav = navs_by_locale.get(locale) or en_nav
        flat, order = [], []

        def walk(items, depth, use_en_titles=False):
            for entry in items or []:
                if isinstance(entry, str):
                    if entry.startswith("http"):
                        flat.append({"kind": "link", "title": entry, "href": entry, "depth": depth})
                        continue
                    title = page_title(entry, locale)
                    href = to_href(entry, locale)
                    flat.append({"kind": "link", "title": title, "href": href, "depth": depth})
                    order.append((href, title))
                elif isinstance(entry, dict):
                    for k, v in entry.items():
                        if isinstance(v, str):
                            if v.startswith("http"):
                                flat.append({"kind": "link", "title": k, "href": v, "depth": depth})
                            else:
                                href = to_href(v, locale)
                                title = page_title(v, locale) if use_en_titles and locale != "en" else k
                                flat.append({"kind": "link", "title": title, "href": href, "depth": depth})
                                order.append((href, title))
                        elif isinstance(v, list):
                            flat.append({"kind": "group", "title": k, "depth": depth})
                            walk(v, depth + 1, use_en_titles)
                elif isinstance(entry, list):
                    walk(entry, depth, use_en_titles)

        walk(base_nav, 0)
        if locale != "en":
            # Locale navigation in mkdocs.yml omits the generated-style API section;
            # append the English API reference subtree so those pages remain reachable.
            api_groups = []
            for entry in en_nav:
                if isinstance(entry, dict):
                    for k, v in entry.items():
                        if k == "API Reference" and isinstance(v, list):
                            api_groups.append((k, v))
            for k, v in api_groups:
                flat.append({"kind": "group", "title": k, "depth": 0})
                walk(v, 1, True)
        return {"locale": locale, "items": flat}, order

    navs, orders = {}, {}
    for loc in cfg.LOCALES:
        navs[loc], orders[loc] = flatten_for(loc)
    return navs, orders


def ui_payload(locale):
    return cfg.UI[locale]


def localize_body(body: str, locale: str) -> str:
    if locale == "en":
        return body
    prefix = cfg.BASE + "/"
    repl_prefix = cfg.BASE + "/" + locale + "/"
    def repl(m):
        attr, val = m.group(1), m.group(2)
        if val.startswith(prefix) and not val.startswith(repl_prefix) and not val.startswith(cfg.BASE + "/assets/"):
            return f'{attr}="{repl_prefix}{val[len(prefix):]}"'
        return m.group(0)
    return re.sub(r'\b(href|src)="([^"]*)"', repl, body)


def make_context(*, name, locale, route_rel, route_url, title, description, body, headings, layout,
                 source_rel, prev=None, next_link=None, site_info=None, body_file=None):
    base = cfg.BASE
    home_href = "/" if locale == "en" else f"/{locale}/"
    toc = [{"id": h["id"], "text": h["text"], "depth": h["depth"]} for h in headings if h["depth"] <= 3]
    return {
        "name": name, "locale": locale, "lang": cfg.LANG_CODES[locale], "route": route_url,
        "href": base + route_url, "title": title, "description": description or "",
        "layout": layout, "body": body, "body_file": body_file or "", "headings": headings, "toc": toc, "source": source_rel,
        "prev": prev, "next": next_link, "canonical": canonical_url(route_url),
        "alternates": build_translations(route_rel, locale),
        "translations": build_translations(route_rel, locale),
        "ui": ui_payload(locale), "home_href": home_href, "base": base,
        "site_title": cfg.SITE_TITLE, "site_subtitle": cfg.SITE_SUBTITLE,
    }


def write_context(name: str, ctx: dict) -> bool:
    return save_json(ROUTES_DIR / f"{name}.json", ctx)


def write_body_file(name: str, html_text: str) -> str:
    rel = f"generated/bodies/{name}.html"
    write_if_changed(ROOT / rel, html_text)
    return rel


def search_record(ctx: dict) -> dict:
    return search_record_parts(ctx["locale"], ctx["title"], cfg.BASE + ctx["route"],
                               ctx.get("headings") or [], ctx.get("body") or "")


def search_record_parts(locale: str, title: str, url: str, headings: list, body_html: str) -> dict:
    text = extract_plain_text(body_html or "")
    return {
        "t": title, "u": url, "l": locale,
        "h": [[h["depth"], h["text"]] for h in headings][:40],
        "x": text[:2000 if cfg.VARIANT == "agent" else 2500],
    }


def update_search_records(updates: dict, removals: dict):
    by_locale = {loc: load_json(SEARCH_DIR / "records" / f"{loc}.json", {}) for loc in cfg.LOCALES}
    changed = False
    for name, rec in updates.items():
        by_locale[rec["l"]][name] = rec
        changed = True
    for name, loc in removals.items():
        if name in by_locale.get(loc, {}):
            del by_locale[loc][name]
            changed = True
    if changed:
        for loc in cfg.LOCALES:
            save_json(SEARCH_DIR / "records" / f"{loc}.json", by_locale[loc])
    return changed


def guide_source_files():
    out = []
    if not cfg.DOCS_ROOT.exists():
        return out
    for p in sorted(cfg.DOCS_ROOT.rglob("*.md")):
        if not p.is_file():
            continue
        rel = p.relative_to(cfg.DOCS_ROOT).as_posix()
        parts = rel.split("/")
        if "ref" in parts or parts[0] in ("scripts", "assets", "stylesheets"):
            continue
        if rel.startswith(("llms", "README")):
            continue
        out.append((p, rel))
    return out


def page_locale(rel: str) -> str:
    first = rel.split("/", 1)[0]
    return first if first in ("ja", "ko", "zh") else "en"


def crossref_replace(text: str, crossrefs: dict, used: list, missing: list) -> str:
    def repl(m):
        label, sym = m.group(1), m.group(2)
        t = crossrefs.get(sym)
        if not t:
            missing.append(sym)
            return label
        used.append(sym)
        return f"[{label}]({t['route']}#{t['id']})"
    return CROSSREF_RE.sub(repl, text)


def render_guide(text: str, rel: str, locale: str, crossrefs: dict, is_home: bool = False):
    meta, body = split_frontmatter(text)
    title = None
    lines = body.splitlines()
    h1_idx = None
    in_fence = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("# "):
            h1_idx = i
            title = re.sub(r"`([^`]*)`", r"\1", line[2:].strip())
            break
        if stripped and not stripped.startswith("<!--"):
            break
    if h1_idx is not None and not is_home:
        lines = lines[:h1_idx] + lines[h1_idx + 1 :]
        body = "\n".join(lines)
    used, missing = [], []
    body = crossref_replace(body, crossrefs, used, missing)
    html = markdown_to_html(body)
    html, headings = process_headings(html)
    html = dedupe_ids(html)
    html = rewrite_html_links(html, rel, locale, None, cfg.MODE, cfg.BASE, cfg.LOCALES)
    if title is None:
        title = rel.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ").title()
    desc = ""
    plain = extract_plain_text(html)
    if plain:
        desc = re.sub(r"\s+", " ", plain)[:180].strip()
    return meta if isinstance(meta, dict) else {}, title, desc, html, headings, used, sorted(set(missing))


def phase_content(manifest: dict, force: bool = False, report_path: Path | None = None) -> dict:
    t0 = time.perf_counter()
    timings = {}
    api_current = load_json(API_CURRENT, {})
    crossrefs = load_json(API_DIR / "crossrefs.json", {})
    navs, orders = parse_nav()
    for loc, nav in navs.items():
        save_json(SITE_DIR / "nav" / f"{loc}.json", nav)
    save_json(SITE_DIR / "site.json", {
        "base": cfg.BASE, "title": cfg.SITE_TITLE, "subtitle": cfg.SITE_SUBTITLE,
        "locales": cfg.LOCALES, "locale_labels": cfg.LOCALE_LABELS,
        "variant": cfg.VARIANT, "upstream_commit": cfg.UPSTREAM_COMMIT,
    })
    asset_version = ""
    for asset_name in ("site.css", "site.js"):
        ap = cfg.PUBLIC / "assets" / asset_name
        if ap.exists():
            asset_version += sha256_file(ap)
    asset_version = sha256_text(asset_version)[:12]
    save_json(SITE_DIR / "assets.json", {
        "version": asset_version,
        "css_url": cfg.BASE + "/assets/site.css?v=" + asset_version,
        "js_url": cfg.BASE + "/assets/site.js?v=" + asset_version,
    })

    prev_pages = manifest.get("pages", {})
    new_pages = {}
    search_updates = {}
    search_removals = {}
    rendered = skipped = 0
    missing_crossrefs = set()

    # Guide specs
    guide_specs = []
    for p, rel in guide_source_files():
        loc = page_locale(rel)
        route = source_to_route(rel)
        route_rel = source_to_route(rel[len(loc) + 1 :], strip_locale=True) if loc != "en" else route
        guide_specs.append({"path": p, "rel": rel, "locale": loc, "route": route, "route_rel": route_rel,
                            "name": page_name_for_route(route)})
    api_specs = []
    for rel, info in api_current.items():
        for loc in cfg.LOCALES:
            en_route = info["route"]
            route = en_route if loc == "en" else "/" + loc + en_route
            name = page_name_for_route(route)
            api_specs.append({"rel": rel, "locale": loc, "route": route, "route_rel": en_route,
                              "name": name, "info": info})
    all_specs = guide_specs + api_specs
    current_names = {s["name"] for s in all_specs} | {"404"}

    for old_name, old_meta in list(prev_pages.items()):
        if old_name not in current_names:
            try: (ROUTES_DIR / f"{old_name}.json").unlink()
            except FileNotFoundError: pass
            try: (BODIES_DIR / f"{old_name}.html").unlink()
            except FileNotFoundError: pass
            search_removals[old_name] = old_meta.get("locale", "en")
            del prev_pages[old_name]

    # Guides
    for spec in guide_specs:
        path: Path = spec["path"]; rel = spec["rel"]; locale = spec["locale"]
        route = spec["route"]; route_rel = spec["route_rel"]; name = spec["name"]
        source_hash = sha256_file(path) + RENDERER_VERSION
        prev_meta = prev_pages.get(name)
        ctx_path = ROUTES_DIR / f"{name}.json"
        full_href = cfg.BASE + route
        prev_link = next_link = None
        order = orders.get(locale, [])
        hrefs = [h for h, _ in order]
        if full_href in hrefs:
            i = hrefs.index(full_href)
            titles = {h: t for h, t in order}
            if i > 0:
                prev_link = {"href": hrefs[i - 1], "title": titles.get(hrefs[i - 1], hrefs[i - 1])}
            if i + 1 < len(hrefs):
                next_link = {"href": hrefs[i + 1], "title": titles.get(hrefs[i + 1], hrefs[i + 1])}
        need = force or prev_meta is None or prev_meta.get("source_hash") != source_hash or not ctx_path.exists() or (cfg.SHARED_API_BODIES and not (BODIES_DIR / f"{name}.html").exists())
        # crossref dependency changes
        if not need and prev_meta:
            used = prev_meta.get("crossrefs") or []
            prev_map = {s: prev_meta.get("crossref_map", {}).get(s) for s in used}
            cur_map = {s: crossrefs.get(s) for s in used}
            if prev_map != cur_map:
                need = True
        if not need and prev_meta:
            ctx = load_json(ctx_path, None)
            if ctx is None:
                need = True
            elif ctx.get("prev") != prev_link or ctx.get("next") != next_link:
                ctx["prev"] = prev_link; ctx["next"] = next_link
                write_context(name, ctx)
                search_updates[name] = search_record(ctx)
                new_pages[name] = prev_meta
                skipped += 1
                continue
            else:
                new_pages[name] = prev_meta
                skipped += 1
                continue
        if need:
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, title, desc, html, headings, used, missing = render_guide(text, rel, locale, crossrefs, is_home=(route_rel == "/"))
            missing_crossrefs.update(missing)
            layout = "home" if route_rel == "/" else "guide"
            body_for_ctx = html
            body_file = None
            if cfg.SHARED_API_BODIES:
                body_file = write_body_file(name, html)
                body_for_ctx = ""
            ctx = make_context(name=name, locale=locale, route_rel=route_rel, route_url=route, title=title,
                               description=desc, body=body_for_ctx, headings=headings, layout=layout,
                               source_rel=rel, prev=prev_link, next_link=next_link, body_file=body_file)
            write_context(name, ctx)
            search_updates[name] = search_record_parts(locale, title, cfg.BASE + route, headings, html)
            new_pages[name] = {"source_hash": source_hash, "locale": locale, "route": route, "title": title,
                               "family": "doc", "source": rel, "crossrefs": used,
                               "crossref_map": {s: crossrefs.get(s) for s in used}}
            rendered += 1

    # API pages
    api_previous = manifest.get("api_files", {})
    api_changed = set()
    for rel, info in api_current.items():
        prev = api_previous.get(rel)
        if force or not prev or prev.get("hash") != info["hash"]:
            api_changed.add(rel)
    for spec in api_specs:
        rel = spec["rel"]; locale = spec["locale"]; route = spec["route"]
        route_rel = spec["route_rel"]; name = spec["name"]; info = spec["info"]
        prev_meta = prev_pages.get(name)
        ctx_path = ROUTES_DIR / f"{name}.json"
        body_path = API_DIR / "pages" / (info["route_name"] + ".json")
        body_data = load_json(body_path, None)
        if body_data is None:
            # missing page body; API phase should have generated it
            continue
        need = force or prev_meta is None or prev_meta.get("source_hash") != info["hash"] or not ctx_path.exists() or (cfg.SHARED_API_BODIES and not (BODIES_DIR / f"{name}.html").exists())
        if not need and prev_meta:
            new_pages[name] = prev_meta
            skipped += 1
            continue
        body_html = localize_body(body_data.get("body", ""), locale)
        body_for_ctx = body_html
        body_file = None
        if cfg.SHARED_API_BODIES:
            body_file = write_body_file(name, body_html)
            body_for_ctx = ""
        ctx = make_context(name=name, locale=locale, route_rel=route_rel, route_url=route,
                           title=body_data.get("title", info.get("title", rel)),
                           description=body_data.get("description", ""), body=body_for_ctx,
                           headings=body_data.get("headings", []), layout="api", source_rel=rel,
                           prev=None, next_link=None, body_file=body_file)
        write_context(name, ctx)
        search_updates[name] = search_record_parts(locale, body_data.get("title", info.get("title", rel)),
                                                   cfg.BASE + route, body_data.get("headings", []), body_html)
        new_pages[name] = {"source_hash": info["hash"], "locale": locale, "route": route,
                           "title": body_data.get("title", info.get("title", rel)),
                           "family": "api", "source": rel}
        rendered += 1
    manifest["api_files"] = {rel: {"hash": info["hash"], "route_name": info["route_name"],
                                   "route": info["route"], "title": info["title"]}
                             for rel, info in api_current.items()}

    # 404 always refreshed (cheap)
    body404 = ('<p>This page was not found. The documentation route may have moved or no longer exists.</p>'
               '<p><a href="' + cfg.BASE + '/">Return to the documentation home</a></p>')
    ctx404 = make_context(name="404", locale="en", route_rel="404", route_url="/404.html", title="Page not found",
                          description="Page not found", body=body404, headings=[], layout="notfound", source_rel="")
    write_context("404", ctx404)
    new_pages["404"] = {"source_hash": sha256_text(body404) + RENDERER_VERSION, "locale": "en",
                        "route": "/404.html", "title": "Page not found", "family": "notfound", "source": ""}
    manifest["pages"] = new_pages
    manifest["missing_crossrefs"] = sorted(missing_crossrefs)

    entries = [{"name": name, "title": new_pages[name].get("title", name), "template": "templates/page.html"}
               for name in sorted(new_pages)]
    write_if_changed(TRACKED, json.dumps({"tracked": entries}, ensure_ascii=False, separators=(",", ":")))
    rows = [{"name": name, "route": new_pages[name].get("route"), "locale": new_pages[name].get("locale"),
             "family": new_pages[name].get("family"), "title": new_pages[name].get("title"),
             "source": new_pages[name].get("source")} for name in sorted(new_pages)]
    write_if_changed(GEN / "routes.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    update_search_records(search_updates, search_removals)
    timings["total"] = round(time.perf_counter() - t0, 3)
    result = {"pages": len(new_pages), "rendered": rendered, "skipped": skipped,
              "api_files": len(api_current), "missing_crossrefs": len(missing_crossrefs),
              "timings": timings}
    if report_path:
        save_json(report_path, result)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["all", "api", "content"], default="all")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--force-api", action="store_true")
    ap.add_argument("--report", default=None)
    args = ap.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    manifest = load_json(MANIFEST_PATH, {})
    manifest.setdefault("pages", {})
    overall = {"phase": args.phase}
    if args.phase in ("all", "api"):
        res = phase_api(manifest, force=args.force_api or args.force)
        overall["api"] = res
        save_json(MANIFEST_PATH, manifest)
    if args.phase in ("all", "content"):
        res = phase_content(manifest, force=args.force, report_path=Path(args.report) if args.report else None)
        overall["content"] = res
        save_json(MANIFEST_PATH, manifest)
    print(json.dumps(overall, ensure_ascii=False))


if __name__ == "__main__":
    main()
