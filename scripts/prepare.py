#!/usr/bin/env python3
"""Incremental documentation preparation for the Python Agents SDK Nift migration."""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import siteconfig as cfg
def _md():
    import mdrender
    return mdrender


def source_to_route(rel: str, strip_locale: bool = False) -> str:
    rel = rel.lstrip("/")
    if rel.endswith(".mdx"):
        rel = rel[:-4]
    elif rel.endswith(".md"):
        rel = rel[:-3]
    parts = rel.split("/")
    loc = ""
    if parts and parts[0] in ("ja", "ko", "zh"):
        if not strip_locale:
            loc = parts[0]
        parts = parts[1:]
    if parts and parts[-1] == "index":
        parts = parts[:-1]
    route = "/" + "/".join(parts)
    if route != "/":
        route += "/"
    if loc:
        route = "/" + loc + route
    return route


def split_frontmatter(text: str):
    return _md().split_frontmatter(text)

GEN = cfg.GENERATED
STATE = GEN / "state"
ROUTES_DIR = GEN / "data" / "routes"
API_DIR = GEN / "api"
BODIES_DIR = GEN / "bodies"
SITE_DIR = GEN / "site"
SEARCH_DIR = GEN / "search"
EXPORT_PLAIN_DIR = GEN / "exports" / "plain"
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


def renderer_context_hash() -> str:
    h = hashlib.sha256()
    h.update(b"nift-docs-renderer-cache-v2\0")
    for rel in ("scripts/mdrender.py", "scripts/prepare.py", "scripts/siteconfig.py",
                "requirements.txt", "requirements-verify.txt", "requirements.lock"):
        fp = ROOT / rel
        if fp.is_file():
            h.update(rel.encode() + b"\0")
            h.update(sha256_file(fp).encode())
    try:
        from importlib import metadata
        for dist in ("markdown", "pymdown-extensions", "Pygments", "PyYAML", "griffe", "griffelib"):
            try:
                version = metadata.version(dist)
            except Exception:
                version = "MISSING"
            h.update(dist.encode() + b"=" + version.encode() + b"\0")
    except Exception:
        h.update(b"metadata-unavailable\0")
    return h.hexdigest()[:16]


RENDERER_VERSION = renderer_context_hash()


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


def minify_html_light(html_text: str) -> str:
    if cfg.VARIANT != "agent":
        return html_text
    # Protect only <pre> blocks; collapse tag-boundary whitespace and newlines elsewhere.
    parts = re.split(r'(<pre\b.*?</pre>)', html_text, flags=re.S | re.I)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r'>\s+<', '><', t)
        t = re.sub(r'\n\s*', ' ', t)
        parts[i] = t.strip()
    return ''.join(parts)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, obj) -> bool:
    return write_if_changed(path, json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def api_index_valid(current) -> bool:
    if not isinstance(current, dict) or not current:
        return False
    for rel, info in current.items():
        if not isinstance(rel, str) or not rel.endswith(".md") or not isinstance(info, dict):
            return False
        if info.get("rel") != rel:
            return False
        for key in ("route_name", "route", "hash"):
            if not isinstance(info.get(key), str) or not info.get(key):
                return False
    return True


def context_content_digest(ctx: dict) -> str:
    payload = {k: v for k, v in ctx.items() if k != "content_digest"}
    return sha256_text(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def valid_cached_context(path: Path, *, name: str, locale: str, route: str, source: str):
    ctx = load_json(path, None)
    if not isinstance(ctx, dict):
        return None
    if ctx.get("name") != name or ctx.get("locale") != locale or ctx.get("route") != route:
        return None
    if ctx.get("source") != source:
        return None
    if not isinstance(ctx.get("body"), str) or not isinstance(ctx.get("headings"), list):
        return None
    if not isinstance(ctx.get("toc"), list):
        return None
    headings = ctx.get("headings") or []
    if not all(isinstance(h, dict) and isinstance(h.get("depth"), int)
               and isinstance(h.get("id"), str) and isinstance(h.get("text"), str) for h in headings):
        return None
    if ctx.get("content_digest") != context_content_digest(ctx):
        return None
    return ctx


def page_meta_ok(meta, *, locale: str, route: str, family: str, source: str) -> bool:
    return (isinstance(meta, dict) and meta.get("locale") == locale and meta.get("route") == route
            and meta.get("family") == family and meta.get("source") == source)


def run_cmd(args, timeout=None):
    t0 = time.perf_counter()
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        sys.stderr.write(f"command failed: {' '.join(map(str,args))}\n{proc.stdout[-2000:]}\n{proc.stderr[-4000:]}\n")
        raise SystemExit(proc.returncode)
    return round(time.perf_counter() - t0, 3), proc.stdout, proc.stderr


def api_source_hash() -> str:
    h = hashlib.sha256()
    h.update(b"nift-python-api-cache-v2\0")
    files = sorted((cfg.SRC_ROOT / "agents").rglob("*.py")) + sorted((cfg.DOCS_ROOT / "ref").rglob("*.md"))
    for p in files:
        h.update(p.relative_to(cfg.UPSTREAM).as_posix().encode())
        h.update(sha256_file(p).encode())
    for rel in ("scripts/extract_api.py", "scripts/mdrender.py", "scripts/siteconfig.py",
                "requirements.txt", "requirements.lock", "requirements-verify.txt"):
        fp = ROOT / rel
        if fp.is_file():
            h.update(rel.encode() + b"\0")
            h.update(sha256_file(fp).encode())
    try:
        from importlib import metadata
        for dist in ("griffe", "griffelib", "markdown", "pymdown-extensions", "Pygments", "PyYAML"):
            try:
                version = metadata.version(dist)
            except Exception:
                version = "MISSING"
            h.update(dist.encode() + b"=" + version.encode() + b"\0")
    except Exception:
        h.update(b"metadata-unavailable\0")
    return h.hexdigest()


def phase_api(manifest: dict, force: bool = False) -> dict:
    sh = api_source_hash()
    prev = manifest.get("api_source_hash")
    existing = load_json(API_CURRENT, None) if API_CURRENT.exists() else None
    outputs_present = (API_CURRENT.exists() and (GEN / "api" / "pages").exists()
                       and api_index_valid(existing))
    if outputs_present and not force and prev == sh:
        for info in existing.values():
            if not (GEN / "api" / "pages" / (info.get("route_name", "") + ".json")).exists():
                outputs_present = False
                break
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
    import unicodedata
    slug = unicodedata.normalize("NFKD", str(title or "")).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^\w\s-]", "", slug).strip().lower()
    slug = re.sub(r"[-\s]+", "-", slug)
    h1_id = slug or "_1"
    if any(h["id"] == h1_id for h in headings):
        h1_id = ""
    return {
        "name": name, "locale": locale, "h1_id": h1_id, "lang": cfg.LANG_CODES[locale], "route": route_url,
        "href": base + route_url, "title": title, "description": description or "",
        "layout": layout, "body": body, "body_file": body_file or "", "has_mermaid": False, "headings": headings, "toc": toc, "source": source_rel,
        "prev": prev, "next": next_link, "canonical": canonical_url(route_url),
        "alternates": build_translations(route_rel, locale),
        "translations": build_translations(route_rel, locale),
        "ui": ui_payload(locale), "home_href": home_href, "base": base,
        "site_title": cfg.SITE_TITLE, "site_subtitle": cfg.SITE_SUBTITLE,
    }


def write_context(name: str, ctx: dict) -> bool:
    ctx["content_digest"] = context_content_digest(ctx)
    return save_json(ROUTES_DIR / f"{name}.json", ctx)


def write_body_file(name: str, html_text: str) -> str:
    rel = f"generated/bodies/{name}.html"
    write_if_changed(ROOT / rel, html_text)
    return rel


def write_export_plain(name: str, title: str, url: str, body_html: str) -> None:
    from mdrender import extract_plain_text
    text = f"\n# {title}\nURL: {url}\n\n{extract_plain_text(body_html)}\n"
    write_if_changed(EXPORT_PLAIN_DIR / (name.replace("/", "__") + ".txt"), text)


def search_record(ctx: dict) -> dict:
    return search_record_parts(ctx["locale"], ctx["title"], cfg.BASE + ctx["route"],
                               ctx.get("headings") or [], ctx.get("body") or "")


def search_record_parts(locale: str, title: str, url: str, headings: list, body_html: str) -> dict:
    from mdrender import extract_plain_text
    text = extract_plain_text(body_html or "")
    return {
        "t": title, "u": url, "l": locale,
        "h": [[h["depth"], h["text"]] for h in headings][:40],
        "x": text[:2000 if cfg.VARIANT == "agent" else 2500],
    }


def update_search_records(updates: dict, removals: dict) -> set[str]:
    if not updates and not removals:
        return set()
    dirty = set()
    by_locale = {}
    for name, rec in updates.items():
        loc = rec["l"]
        dirty.add(loc)
        if loc not in by_locale:
            by_locale[loc] = load_json(SEARCH_DIR / "records" / f"{loc}.json", {})
        by_locale[loc][name] = rec
    for name, loc in removals.items():
        dirty.add(loc)
        if loc not in by_locale:
            by_locale[loc] = load_json(SEARCH_DIR / "records" / f"{loc}.json", {})
        if name in by_locale[loc]:
            del by_locale[loc][name]
    for loc in sorted(dirty):
        save_json(SEARCH_DIR / "records" / f"{loc}.json", by_locale[loc])
    return dirty


def nav_stamp() -> str:
    h = hashlib.sha256()
    h.update((cfg.UPSTREAM / "mkdocs.yml").read_bytes())
    h.update(repr((cfg.LOCALES, cfg.LOCALE_LABELS, cfg.BASE)).encode())
    for pth, rel in guide_source_files():
        st = pth.stat()
        h.update(rel.encode()); h.update(str(st.st_size).encode()); h.update(str(st.st_mtime_ns).encode())
    return h.hexdigest()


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
    from mdrender import dedupe_ids, extract_plain_text, markdown_to_html, process_headings, rewrite_html_links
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
    desc = str(meta.get("description") or "") if isinstance(meta, dict) else ""
    if not desc:
        plain = extract_plain_text(html)
        if plain:
            desc = re.sub(r"\s+", " ", plain)[:180].strip()
    return meta if isinstance(meta, dict) else {}, title, desc, html, headings, used, sorted(set(missing))


_GUIDE_TASKS = None
_GUIDE_CROSSREFS = None


def _guide_render_worker(index):
    spec = _GUIDE_TASKS[index]
    path = Path(spec["path"])
    text = path.read_text(encoding="utf-8", errors="replace")
    result = render_guide(text, spec["rel"], spec["locale"], _GUIDE_CROSSREFS,
                          is_home=(spec["route_rel"] == "/"))
    return index, result


def phase_content(manifest: dict, force: bool = False, report_path: Path | None = None) -> dict:
    t0 = time.perf_counter()
    timings = {}
    api_current = load_json(API_CURRENT, None)
    if not api_index_valid(api_current):
        raise SystemExit("generated/state/api-current.json is corrupt or incomplete; re-run scripts/build.py or scripts/extract_api.py")
    prev_pages = manifest.get("pages", {})
    old_names = set(prev_pages.keys())
    new_pages = {}
    search_updates = {}
    search_removals = {}
    rendered = 0
    skipped = 0
    english_changed = False
    manifest_changed = False
    missing_crossrefs = set()

    # Assets/site metadata (small; write only when changed)
    asset_version = ""
    for asset_name in ("site.css", "site.js"):
        ap = cfg.PUBLIC / "assets" / asset_name
        if ap.exists():
            asset_version += sha256_file(ap)
    asset_version = sha256_text(asset_version)[:12]
    if save_json(SITE_DIR / "site.json", {
        "base": cfg.BASE,
        "origin": cfg.SITE_ORIGIN, "title": cfg.SITE_TITLE, "subtitle": cfg.SITE_SUBTITLE,
        "locales": cfg.LOCALES, "locale_labels": cfg.LOCALE_LABELS,
        "variant": cfg.VARIANT, "upstream_commit": cfg.UPSTREAM_COMMIT,
    }):
        manifest_changed = True
    if save_json(SITE_DIR / "assets.json", {
        "version": asset_version,
        "css_url": cfg.BASE + "/assets/site.css?v=" + asset_version,
        "js_url": cfg.BASE + "/assets/site.js?v=" + asset_version,
    }):
        manifest_changed = True

    # Navigation (cached unless source structure/titles change or files missing)
    t_nav = time.perf_counter()
    nstamp = nav_stamp()
    nav_files_ok = all((SITE_DIR / "nav" / f"{loc}.json").exists() for loc in cfg.LOCALES)
    if force or not nav_files_ok or manifest.get("nav_stamp") != nstamp or not manifest.get("nav_order"):
        navs, orders = parse_nav()
        for loc, nav in navs.items():
            save_json(SITE_DIR / "nav" / f"{loc}.json", nav)
        manifest["nav_order"] = orders
        manifest["nav_stamp"] = nstamp
        manifest_changed = True
    else:
        orders = manifest.get("nav_order", {})
    timings["nav"] = round(time.perf_counter() - t_nav, 4)

    # Precompute prev/next maps once per locale
    nav_neighbors = {}
    for loc in cfg.LOCALES:
        order = orders.get(loc) or []
        hrefs = [h for h, _ in order]
        titles = {h: t for h, t in order}
        mp = {}
        for i, h in enumerate(hrefs):
            prev_link = {"href": hrefs[i - 1], "title": titles.get(hrefs[i - 1], hrefs[i - 1])} if i > 0 else None
            next_link = {"href": hrefs[i + 1], "title": titles.get(hrefs[i + 1], hrefs[i + 1])} if i + 1 < len(hrefs) else None
            mp[h] = (prev_link, next_link)
        nav_neighbors[loc] = mp

    # Guide and API specifications
    guide_specs = []
    for pth, rel in guide_source_files():
        loc = page_locale(rel)
        route = source_to_route(rel)
        route_rel = source_to_route(rel[len(loc) + 1 :], strip_locale=True) if loc != "en" else route
        guide_specs.append({"path": pth, "rel": rel, "locale": loc, "route": route,
                            "route_rel": route_rel, "name": page_name_for_route(route)})
    api_page_specs = []
    for rel, info in api_current.items():
        en_route = info["route"]
        for loc in cfg.LOCALES:
            route = en_route if loc == "en" else "/" + loc + en_route
            api_page_specs.append({"rel": rel, "locale": loc, "route": route, "route_rel": en_route,
                                   "name": page_name_for_route(route), "info": info})
    current_names = {s["name"] for s in guide_specs} | {s["name"] for s in api_page_specs} | {"404"}

    # Remove stale pages and caches
    for old_name, old_meta in list(prev_pages.items()):
        if old_name not in current_names:
            for fp in (ROUTES_DIR / f"{old_name}.json", BODIES_DIR / f"{old_name}.html",
                       EXPORT_PLAIN_DIR / (old_name.replace("/", "__") + ".txt")):
                try:
                    fp.unlink()
                except FileNotFoundError:
                    pass
            search_removals[old_name] = old_meta.get("locale", "en")
            if old_meta.get("locale", "en") == "en":
                english_changed = True
            del prev_pages[old_name]
            manifest_changed = True
    route_set_changed = old_names != current_names

    # Crossrefs: only load when a guide needs rendering or the index changed
    crossrefs_path = API_DIR / "crossrefs.json"
    crossrefs_hash = sha256_file(crossrefs_path)[:24] if crossrefs_path.exists() else ""
    crossrefs_changed = manifest.get("crossrefs_hash") != crossrefs_hash
    crossrefs = None

    def get_crossrefs():
        nonlocal crossrefs
        if crossrefs is None:
            crossrefs = load_json(crossrefs_path, {})
        return crossrefs

    # Guides
    t_guides = time.perf_counter()
    to_render = []
    for spec in guide_specs:
        path = spec["path"]; rel = spec["rel"]; locale = spec["locale"]
        route = spec["route"]; route_rel = spec["route_rel"]; name = spec["name"]
        source_hash = sha256_file(path) + RENDERER_VERSION
        prev_meta = prev_pages.get(name)
        ctx_path = ROUTES_DIR / f"{name}.json"
        body_path = BODIES_DIR / f"{name}.html"
        full_href = cfg.BASE + route
        prev_link, next_link = nav_neighbors.get(locale, {}).get(full_href, (None, None))
        cached_ctx = valid_cached_context(ctx_path, name=name, locale=locale, route=route, source=rel) if ctx_path.exists() else None
        prev_ok = page_meta_ok(prev_meta, locale=locale, route=route, family="doc", source=rel)
        need = bool(force or not prev_ok or prev_meta.get("source_hash") != source_hash
                    or cached_ctx is None or (cfg.SHARED_API_BODIES and not body_path.exists()))
        if not need and prev_ok and crossrefs_changed:
            used = prev_meta.get("crossrefs") or []
            if used:
                cr = get_crossrefs()
                prev_map = prev_meta.get("crossref_map") or {}
                if any(cr.get(sym) != prev_map.get(sym) for sym in used):
                    need = True
        if not need and prev_ok:
            if prev_meta.get("prev") != prev_link or prev_meta.get("next") != next_link:
                ctx = cached_ctx
                ctx["prev"] = prev_link; ctx["next"] = next_link
                write_context(name, ctx)
                search_updates[name] = search_record(ctx)
                meta = dict(prev_meta); meta["prev"] = prev_link; meta["next"] = next_link
                new_pages[name] = meta
                manifest_changed = True
                skipped += 1
                continue
            else:
                new_pages[name] = prev_meta
                skipped += 1
                continue
        if need:
            to_render.append((spec, source_hash, prev_link, next_link))

    guide_rendered = {}
    if to_render:
        cr = get_crossrefs()
        if len(to_render) > 4 and hasattr(os, "fork"):
            import mdrender  # preload once; fork workers share parser module
            global _GUIDE_TASKS, _GUIDE_CROSSREFS
            _GUIDE_TASKS = [t[0] for t in to_render]
            _GUIDE_CROSSREFS = cr
            import multiprocessing as mp
            ctxmp = mp.get_context("fork")
            workers = min(6, os.cpu_count() or 2, len(to_render))
            with ctxmp.Pool(processes=workers) as pool:
                for idx, res in pool.map(_guide_render_worker, range(len(to_render))):
                    guide_rendered[idx] = res
        else:
            for idx, (spec, _sh, _p, _n) in enumerate(to_render):
                text = Path(spec["path"]).read_text(encoding="utf-8", errors="replace")
                guide_rendered[idx] = render_guide(text, spec["rel"], spec["locale"], cr,
                                                   is_home=(spec["route_rel"] == "/"))

    for idx, (spec, source_hash, prev_link, next_link) in enumerate(to_render):
        path = spec["path"]; rel = spec["rel"]; locale = spec["locale"]
        route = spec["route"]; route_rel = spec["route_rel"]; name = spec["name"]
        meta, title, desc, html, headings, used, missing = guide_rendered[idx]
        missing_crossrefs.update(missing)
        if cfg.VARIANT == "agent":
            html = minify_html_light(html)
        layout = "home" if route_rel == "/" else "guide"
        if layout == "home":
            html = html.replace("<h1>", '<h1 id="openai-agents-sdk">', 1)
        body_for_ctx = html
        body_file = None
        if cfg.SHARED_API_BODIES:
            body_file = write_body_file(name, html)
            body_for_ctx = ""
        ctx = make_context(name=name, locale=locale, route_rel=route_rel, route_url=route, title=title,
                           description=desc, body=body_for_ctx, headings=headings, layout=layout,
                           source_rel=rel, prev=prev_link, next_link=next_link, body_file=body_file)
        ctx["has_mermaid"] = 'class="mermaid"' in html
        write_context(name, ctx)
        if locale == "en":
            write_export_plain(name, title, cfg.BASE + route, html)
            english_changed = True
        search_updates[name] = search_record_parts(locale, title, cfg.BASE + route, headings, html)
        new_pages[name] = {"source_hash": source_hash, "locale": locale, "route": route, "title": title,
                           "family": "doc", "source": rel, "prev": prev_link, "next": next_link,
                           "crossrefs": used, "crossref_map": {sym: get_crossrefs().get(sym) for sym in used}}
        rendered += 1
        manifest_changed = True
    timings["guides"] = round(time.perf_counter() - t_guides, 3)

    # API pages
    t_api = time.perf_counter()
    api_previous = manifest.get("api_files", {})
    api_body_cache = {}
    for spec in api_page_specs:
        rel = spec["rel"]; locale = spec["locale"]; route = spec["route"]
        route_rel = spec["route_rel"]; name = spec["name"]; info = spec["info"]
        prev_meta = prev_pages.get(name)
        ctx_path = ROUTES_DIR / f"{name}.json"
        body_path = BODIES_DIR / f"{name}.html"
        source_hash = info["hash"] + RENDERER_VERSION
        cached_ctx = valid_cached_context(ctx_path, name=name, locale=locale, route=route, source=rel) if ctx_path.exists() else None
        prev_ok = page_meta_ok(prev_meta, locale=locale, route=route, family="api", source=rel)
        need = bool(force or not prev_ok or prev_meta.get("source_hash") != source_hash
                    or cached_ctx is None or (cfg.SHARED_API_BODIES and not body_path.exists()))
        if not need and prev_ok:
            new_pages[name] = prev_meta
            skipped += 1
            continue
        body_json_path = API_DIR / "pages" / (info["route_name"] + ".json")
        if rel not in api_body_cache:
            api_body_cache[rel] = load_json(body_json_path, None)
        body_data = api_body_cache[rel]
        if body_data is None:
            raise SystemExit(f"missing generated API body for {rel}; re-run API extraction")
        body_html = localize_body(body_data.get("body", ""), locale)
        if cfg.VARIANT == "agent":
            body_html = minify_html_light(body_html)
        body_for_ctx = body_html
        body_file = None
        if cfg.SHARED_API_BODIES:
            body_file = write_body_file(name, body_html)
            body_for_ctx = ""
        title = body_data.get("title", info.get("title", rel))
        ctx = make_context(name=name, locale=locale, route_rel=route_rel, route_url=route,
                           title=title, description=body_data.get("description", ""),
                           body=body_for_ctx, headings=body_data.get("headings", []), layout="api",
                           source_rel=rel, prev=None, next_link=None, body_file=body_file)
        write_context(name, ctx)
        if locale == "en":
            write_export_plain(name, title, cfg.BASE + route, body_html)
            english_changed = True
        search_updates[name] = search_record_parts(locale, title, cfg.BASE + route,
                                                   body_data.get("headings", []), body_html)
        new_pages[name] = {"source_hash": source_hash, "locale": locale, "route": route,
                           "title": title, "family": "api", "source": rel}
        rendered += 1
        manifest_changed = True
    timings["api"] = round(time.perf_counter() - t_api, 3)
    new_api_files = {rel: {"hash": info["hash"], "route_name": info["route_name"],
                           "route": info["route"], "title": info["title"]}
                     for rel, info in api_current.items()}
    if new_api_files != api_previous:
        manifest["api_files"] = new_api_files
        manifest_changed = True
    # drop stale API body caches if any remain
    if api_previous:
        for rel in set(api_previous) - set(api_current):
            old = api_previous.get(rel) or {}
            rn = old.get("route_name")
            if rn:
                try:
                    (API_DIR / "pages" / (rn + ".json")).unlink()
                except FileNotFoundError:
                    pass

    # 404 page: only rewrite when changed or missing
    body404 = ('<p>This page was not found. The documentation route may have moved or no longer exists.</p>'
               '<p><a href="' + cfg.BASE + '/">Return to the documentation home</a></p>')
    h404 = sha256_text(body404) + RENDERER_VERSION
    prev404 = prev_pages.get("404")
    prev404_ok = page_meta_ok(prev404, locale="en", route="/404.html", family="notfound", source="")
    ctx404 = valid_cached_context(ROUTES_DIR / "404.json", name="404", locale="en", route="/404.html", source="") if (ROUTES_DIR / "404.json").exists() else None
    if force or not prev404_ok or prev404.get("source_hash") != h404 or ctx404 is None:
        ctx404 = make_context(name="404", locale="en", route_rel="404", route_url="/404.html",
                              title="Page not found", description="Page not found", body=body404,
                              headings=[], layout="notfound", source_rel="")
        write_context("404", ctx404)
        new_pages["404"] = {"source_hash": h404, "locale": "en", "route": "/404.html",
                            "title": "Page not found", "family": "notfound", "source": ""}
        rendered += 1
        english_changed = True
        manifest_changed = True
    else:
        new_pages["404"] = prev404
        skipped += 1

    if crossrefs_changed:
        manifest["crossrefs_hash"] = crossrefs_hash
        manifest_changed = True
    manifest["missing_crossrefs"] = sorted(missing_crossrefs)

    manifest["pages"] = new_pages
    if rendered or route_set_changed or force or not TRACKED.exists() or not (GEN / "routes.jsonl").exists():
        entries = [{"name": name, "title": new_pages[name].get("title", name), "template": "templates/page.html"}
                   for name in sorted(new_pages)]
        write_if_changed(TRACKED, json.dumps({"tracked": entries}, ensure_ascii=False, separators=(",", ":")))
        rows = [{"name": name, "route": new_pages[name].get("route"), "locale": new_pages[name].get("locale"),
                 "family": new_pages[name].get("family"), "title": new_pages[name].get("title"),
                 "source": new_pages[name].get("source")} for name in sorted(new_pages)]
        write_if_changed(GEN / "routes.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")

    t_s = time.perf_counter()
    search_locales = update_search_records(search_updates, search_removals)
    timings["search_records"] = round(time.perf_counter() - t_s, 4)
    timings["total"] = round(time.perf_counter() - t0, 4)
    result = {"pages": len(new_pages), "rendered": rendered, "skipped": skipped,
              "api_files": len(api_current), "route_set_changed": route_set_changed,
              "english_changed": english_changed, "manifest_changed": manifest_changed,
              "search_locales": sorted(search_locales), "timings": timings}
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
