#!/usr/bin/env python3
"""Extract Python API metadata with Griffe and render incremental reference pages.

Griffe is the structured inspection layer underneath mkdocstrings. Using it directly
keeps docstring parsing, aliases, inherited members and signatures independent of
MkDocs page rendering. Only reference pages whose source dependencies changed are
regenerated; no MkDocs HTML is consumed.
"""
from __future__ import annotations
import argparse, hashlib, html, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import siteconfig as cfg
from mdrender import (
    dedupe_ids, extract_plain_text, markdown_to_html, process_headings, rewrite_html_links,
    split_frontmatter,
)

import griffe

GEN = cfg.GENERATED
API = GEN / "api"
PAGES = API / "pages"
CROSSREFS_PATH = API / "crossrefs.json"
STATE_PATH = API / "state.json"
CURRENT_PATH = GEN / "state" / "api-current.json"
DOCS = cfg.DOCS_ROOT
UPSTREAM = cfg.UPSTREAM

CROSSREF_RE = re.compile(r"\[([^\]]+)\]\[([A-Za-z_][\w.]*)\]")
H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)
DIRECTIVE_RE = re.compile(r"^:::\s+([A-Za-z_][\w.]*)\s*$")


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_text(p.read_text(encoding="utf-8", errors="replace"))


def write_if_changed(p: Path, text: str) -> bool:
    if p.exists() and p.read_text(encoding="utf-8", errors="replace") == text:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return True


def resolve_path(root, path: str):
    cur = root
    rp = getattr(root, "path", None)
    if path == rp:
        return root
    if rp and path.startswith(rp + "."):
        path = path[len(rp) + 1 :]
    for part in path.split("."):
        if cur is None or not hasattr(cur, "members"):
            return None
        cur = cur.members.get(part)
        if cur is None:
            return None
        if getattr(cur, "is_alias", False):
            try:
                cur = cur.final_target
            except Exception:
                return None
    return cur


def kind_name(obj) -> str:
    try:
        return obj.kind.name.lower()
    except Exception:
        return "object"


def file_rel(obj) -> str | None:
    for attr in ("filepath",):
        try:
            fp = getattr(obj, attr, None)
            if fp:
                p = Path(fp)
                try:
                    return p.resolve().relative_to(UPSTREAM.resolve()).as_posix()
                except Exception:
                    return str(p)
        except Exception:
            pass
    return None


def resolve_alias(obj):
    if obj is None:
        return None
    if getattr(obj, "is_alias", False):
        try:
            return obj.final_target
        except Exception:
            return None
    return obj


def label_text(obj) -> str:
    try:
        labels = set(obj.labels)
    except Exception:
        labels = set()
    k = kind_name(obj)
    if k == "class":
        return "dataclass" if "dataclass" in labels else "class"
    if k == "function":
        if "async" in labels:
            return "async function"
        if "property" in labels:
            return "property"
        return "function"
    if k == "attribute":
        return "attribute"
    if k in ("type_alias", "typealias"):
        return "type alias"
    return k.replace("_", " ")


def render_md_with_crossrefs(text: str, crossrefs: dict, missing: list | None = None) -> str:
    def repl(m):
        label, sym = m.group(1), m.group(2)
        target = crossrefs.get(sym)
        if not target:
            if missing is not None:
                missing.append(sym)
            return label
        return f"[{label}]({target['route']}#{target['id']})"
    text = CROSSREF_RE.sub(repl, text)
    return markdown_to_html(text)


def inline_md(text: str, crossrefs: dict, missing: list | None = None) -> str:
    h = render_md_with_crossrefs(text or "", crossrefs, missing)
    h = h.strip()
    if h.startswith("<p>") and h.endswith("</p>") and h.count("<p>") == 1:
        return h[3:-4]
    return h


def render_docstring(obj, crossrefs: dict, missing: list | None = None) -> str:
    doc = getattr(obj, "docstring", None)
    if not doc:
        return ""
    parts = []
    try:
        sections = doc.parsed
    except Exception:
        sections = []
    if not sections:
        return f'<div class="doc-contents">{render_md_with_crossrefs(doc.value, crossrefs, missing)}</div>'
    for sec in sections:
        k = getattr(sec.kind, "name", str(sec.kind)).lower()
        val = sec.value
        if k == "text":
            parts.append(render_md_with_crossrefs(str(val), crossrefs, missing))
        elif k in ("parameters", "other_parameters", "attributes"):
            rows = []
            for p in val or []:
                name = html.escape(str(getattr(p, "name", "")))
                ann = getattr(p, "annotation", None)
                ann_s = html.escape(str(ann)) if ann not in (None, "") else ""
                default = getattr(p, "default", None)
                desc = inline_md(str(getattr(p, "description", "") or ""), crossrefs, missing)
                meta = []
                if ann_s:
                    meta.append(f"<code>{ann_s}</code>")
                if default not in (None, ""):
                    meta.append(f"default <code>{html.escape(str(default))}</code>")
                meta_html = f' <span class="param-meta">({", ".join(meta)})</span>' if meta else ""
                rows.append(f'<li><code class="param-name">{name}</code>{meta_html} – {desc}</li>')
            if rows:
                label = {"parameters": "Parameters", "other_parameters": "Other parameters", "attributes": "Attributes"}[k]
                parts.append(f'<div class="doc-section"><p class="doc-section-title">{label}</p><ul class="param-list">{"".join(rows)}</ul></div>')
        elif k == "returns":
            items = val if isinstance(val, list) else [val]
            rows = []
            for r in items:
                ann = getattr(r, "annotation", None)
                desc = inline_md(str(getattr(r, "description", "") or ""), crossrefs, missing)
                ann_html = f' <code>{html.escape(str(ann))}</code>' if ann not in (None, "") else ""
                rows.append(f"<li>{desc}{ann_html}</li>")
            if rows:
                parts.append(f'<div class="doc-section"><p class="doc-section-title">Returns</p><ul class="param-list">{"".join(rows)}</ul></div>')
        elif k == "raises":
            rows = []
            for r in val or []:
                ann = getattr(r, "annotation", None)
                desc = inline_md(str(getattr(r, "description", "") or ""), crossrefs, missing)
                ann_html = f'<code>{html.escape(str(ann))}</code> ' if ann not in (None, "") else ""
                rows.append(f"<li>{ann_html}– {desc}</li>")
            if rows:
                parts.append(f'<div class="doc-section"><p class="doc-section-title">Raises</p><ul class="param-list">{"".join(rows)}</ul></div>')
        elif k in ("examples", "example"):
            txt = val if isinstance(val, str) else "\n\n".join(getattr(x, "value", str(x)) for x in (val or []))
            parts.append(f'<div class="doc-section"><p class="doc-section-title">Examples</p>{render_md_with_crossrefs(str(txt), crossrefs, missing)}</div>')
        else:
            txt = val if isinstance(val, str) else str(val)
            parts.append(render_md_with_crossrefs(txt, crossrefs, missing))
    body = "".join(parts)
    return f'<div class="doc-contents">{body}</div>'


def signature_html(obj) -> str:
    k = kind_name(obj)
    sig = ""
    try:
        sig = str(obj.signature())
    except Exception:
        sig = ""
    if not sig:
        if k in ("attribute",):
            val = getattr(obj, "value", None)
            ann = getattr(obj, "annotation", None)
            sig = obj.name + (f": {ann}" if ann else "") + (f" = {val}" if val is not None else "")
        elif k in ("type_alias", "typealias"):
            val = getattr(obj, "value", "")
            sig = f"type {obj.name} = {val}"
        elif k == "class":
            sig = f"class {obj.name}"
        elif k == "function":
            sig = f"def {obj.name}(...)"
        else:
            sig = str(getattr(obj, "name", "object"))
    if k == "class" and not sig.startswith("class "):
        sig = "class " + sig
    elif k == "function" and not sig.startswith(("def ", "async def ")):
        sig = "def " + sig
    return f'<div class="api-signature"><pre><code class="language-python">{html.escape(sig)}</code></pre></div>'


PUBLIC_KINDS = {"class", "function", "attribute", "type_alias", "typealias", "property"}


def own_public_members(obj):
    out = []
    for name, member in getattr(obj, "members", {}).items():
        if name.startswith("_"):
            continue
        if getattr(member, "is_alias", False):
            continue
        if not getattr(member, "is_public", True):
            continue
        k = kind_name(member)
        if k == "module":
            continue
        if k in PUBLIC_KINDS:
            out.append((name, member))
    return out


def inherited_public_members(obj):
    out = []
    own = set(getattr(obj, "members", {}).keys())
    try:
        inherited = getattr(obj, "inherited_members", {}) or {}
    except Exception:
        inherited = {}
    for name, alias in inherited.items():
        if name.startswith("_") or name in own:
            continue
        target = resolve_alias(alias)
        if target is None:
            continue
        k = kind_name(target)
        if k in PUBLIC_KINDS:
            out.append((name, target, alias))
    return out


def base_names(obj) -> list[str]:
    out = []
    for b in getattr(obj, "bases", []) or []:
        try:
            out.append(str(getattr(b, "value", b)))
        except Exception:
            pass
    return out


class PagePlan:
    def __init__(self, rel: str, route: str, route_name: str):
        self.rel = rel
        self.route = route
        self.route_name = route_name
        self.title = ""
        self.segments = []  # ("md", text) | ("api", path, obj, options)
        self.entries = []  # (path, anchor, page_route)
        self.deps = set([rel])
        self.warnings = []
        self.ref_hash = ""
        self.dep_hash = ""
        self.content_hash = ""
        self.body_hash = ""


def parse_ref_stub(rel: str, text: str) -> tuple[str, list, list[str]]:
    meta, body = split_frontmatter(text)
    lines = body.splitlines()
    title = ""
    segments = []
    md_buf = []
    warnings = []

    def flush():
        nonlocal md_buf
        if md_buf:
            txt = "\n".join(md_buf).strip()
            if txt:
                segments.append(("md", txt))
            md_buf = []

    i = 0
    while i < len(lines):
        line = lines[i]
        m = DIRECTIVE_RE.match(line.strip())
        if m:
            flush()
            path = m.group(1)
            i += 1
            opt_lines = []
            while i < len(lines) and (lines[i].startswith("    ") or lines[i].startswith("\t") or lines[i].strip() == ""):
                if lines[i].strip() == "":
                    # peek: keep blank only if next line indented
                    j = i + 1
                    if j < len(lines) and (lines[j].startswith("    ") or lines[j].startswith("\t")):
                        opt_lines.append("")
                        i += 1
                        continue
                    break
                opt_lines.append(lines[i])
                i += 1
            members = []
            in_members = False
            for ol in opt_lines:
                s = ol.strip()
                if s.startswith("members:"):
                    in_members = True
                    continue
                if in_members:
                    if s.startswith("- "):
                        members.append(s[2:].strip())
                    elif s and not s.startswith("#"):
                        in_members = False
            segments.append(("api", path, None, {"members": members} if members else {}))
            continue
        if line.startswith("# ") and not title:
            title = re.sub(r"`([^`]*)`", r"\1", line[2:].strip())
            i += 1
            continue
        md_buf.append(line)
        i += 1
    flush()
    return title, segments, warnings


def collect_api_entries(obj, anchor_prefix, route, inherited=True):
    """Return entries/deps for an object rendered in a reference page."""
    entries = []
    deps = set()
    obj = resolve_alias(obj)
    if obj is None:
        return entries, deps
    fr = file_rel(obj)
    if fr: deps.add(fr)
    k = kind_name(obj)
    if k == "module":
        for name, member in own_public_members(obj):
            member_r = resolve_alias(member) or member
            fr = file_rel(member_r)
            if fr: deps.add(fr)
            anchor = getattr(member_r, "path", None) or (anchor_prefix + "." + name)
            entries.append((anchor, anchor, route))
            if getattr(member, "path", None) and member.path != anchor:
                entries.append((member.path, anchor, route))
            if kind_name(member_r) == "class":
                for mn, mm in own_public_members(member_r):
                    ma = anchor + "." + mn
                    entries.append((ma, ma, route))
                    fr = file_rel(mm)
                    if fr: deps.add(fr)
                if inherited:
                    for mn, mm, al in inherited_public_members(member_r):
                        ma = anchor + "." + mn
                        entries.append((ma, ma, route))
                        if getattr(al, "path", None): entries.append((al.path, ma, route))
                        fr = file_rel(mm)
                        if fr: deps.add(fr)
    elif k == "class":
        anchor = anchor_prefix or getattr(obj, "path", obj.name)
        entries.append((anchor, anchor, route))
        if getattr(obj, "path", None) and obj.path != anchor:
            entries.append((obj.path, anchor, route))
        for name, member in own_public_members(obj):
            ma = anchor + "." + name
            entries.append((ma, ma, route))
            fr = file_rel(member)
            if fr: deps.add(fr)
            if getattr(member, "path", None) and member.path != ma:
                entries.append((member.path, ma, route))
        if inherited:
            for name, member, al in inherited_public_members(obj):
                ma = anchor + "." + name
                entries.append((ma, ma, route))
                if getattr(al, "path", None): entries.append((al.path, ma, route))
                fr = file_rel(member)
                if fr: deps.add(fr)
    else:
        anchor = anchor_prefix or getattr(obj, "path", obj.name)
        entries.append((anchor, anchor, route))
        if getattr(obj, "path", None) and obj.path != anchor:
            entries.append((obj.path, anchor, route))
    return entries, deps


def render_object(obj, anchor: str, level: int, route: str, crossrefs: dict, missing: list, inherited=True, prefix: str | None = None, seen: set | None = None) -> str:
    seen = seen or set()
    obj = resolve_alias(obj)
    if obj is None:
        return ""
    key = (anchor, id(obj))
    if key in seen:
        return ""
    seen.add(key)
    k = kind_name(obj)
    display = getattr(obj, "name", None) or anchor.rsplit(".", 1)[-1]
    if prefix:
        display = prefix
    lvl = max(2, min(6, level))
    heading = (
        f'<h{lvl} id="{html.escape(anchor)}" class="doc-heading">'
        f'<span class="doc-object-name">{html.escape(str(display))}</span>'
        f'<span class="doc-kind">{html.escape(label_text(obj))}</span></h{lvl}>'
    )
    sig = signature_html(obj)
    doc = render_docstring(obj, crossrefs, missing)
    parts = [f'<section class="api-object api-{k}">{heading}{sig}{doc}']
    if k == "module":
        for name, member in own_public_members(obj):
            mr = resolve_alias(member)
            if mr is None:
                continue
            ma = getattr(mr, "path", None) or (anchor + "." + name)
            parts.append(render_object(mr, ma, lvl + 1, route, crossrefs, missing, inherited=inherited, seen=seen))
    elif k == "class":
        for name, member in own_public_members(obj):
            ma = anchor + "." + name
            mr = resolve_alias(member)
            if mr is None:
                continue
            parts.append(render_object(mr, ma, lvl + 1, route, crossrefs, missing, inherited=False, seen=seen))
        if inherited:
            for name, member, al in inherited_public_members(obj):
                ma = anchor + "." + name
                mr = resolve_alias(member)
                if mr is None:
                    continue
                inh = render_object(mr, ma, lvl + 1, route, crossrefs, missing, inherited=False, seen=seen)
                if inh:
                    base_path = getattr(al, "path", "")
                    inh = inh.replace('</section>', f'<p class="inherited-note">Inherited from <code>{html.escape(str(base_path))}</code></p></section>', 1)
                    parts.append(inh)
    parts.append("</section>")
    return "".join(parts)


def build_plan(rel: str, root) -> PagePlan:
    p = DOCS / rel
    text = p.read_text(encoding="utf-8", errors="replace")
    title, segments, warnings = parse_ref_stub(rel, text)
    route_name = source_route_name(rel)
    route = "/" + route_name[: -len("index")]
    if not route.endswith("/"):
        route += "/"
    plan = PagePlan(rel, route, route_name)
    plan.title = title or rel
    plan.warnings.extend(warnings)
    plan.segments = []
    for kind, *rest in segments:
        if kind == "md":
            plan.segments.append(("md", rest[0]))
        else:
            path, _, options = rest
            obj = resolve_path(root, path)
            if obj is None:
                plan.warnings.append(f"unresolved directive {path}")
                plan.segments.append(("md", f"`{path}`"))
                continue
            target = resolve_alias(obj)
            if target is None:
                plan.warnings.append(f"unresolved alias directive {path}")
                continue
            plan.segments.append(("api", path, obj, options))
            if kind_name(target) == "module":
                members = options.get("members") or []
                if members:
                    for name in members:
                        member = getattr(target, "members", {}).get(name)
                        if member is None:
                            plan.warnings.append(f"missing member {name} in {path}")
                            continue
                        mr = resolve_alias(member)
                        if mr is None:
                            plan.warnings.append(f"unresolved alias member {name} in {path}")
                            continue
                        anchor = getattr(mr, "path", None) or f"{target.path}.{name}"
                        entries, deps = collect_api_entries(mr, anchor, route)
                        plan.entries.extend(entries)
                        plan.deps.update(deps)
                        if getattr(member, "path", None) and member.path != anchor:
                            plan.entries.append((member.path, anchor, route))
                else:
                    entries, deps = collect_api_entries(target, None, route)
                    plan.entries.extend(entries)
                    plan.deps.update(deps)
            else:
                entries, deps = collect_api_entries(target, getattr(target, "path", None), route)
                plan.entries.extend(entries)
                plan.deps.update(deps)
    plan.ref_hash = sha256_text(text)
    dep_hash = hashlib.sha256()
    for d in sorted(x for x in plan.deps if x != rel):
        fp = UPSTREAM / d
        dep_hash.update(d.encode())
        dep_hash.update(sha256_file(fp).encode() if fp.exists() else b"MISSING")
    plan.dep_hash = dep_hash.hexdigest()
    return plan


def source_route_name(rel: str) -> str:
    r = rel.lstrip("/")
    if r.endswith(".md"):
        r = r[:-3]
    if r.endswith("/index"):
        return r
    return r + "/index"


def render_plan(plan: PagePlan, root, crossrefs: dict) -> dict:
    missing = []
    blocks = []
    for seg in plan.segments:
        if seg[0] == "md":
            blocks.append(("md", seg[1]))
        else:
            _, path, obj, options = seg
            target = resolve_alias(obj)
            html_parts = []
            if kind_name(target) == "module":
                members = options.get("members") or []
                if members:
                    for name in members:
                        member = getattr(target, "members", {}).get(name)
                        mr = resolve_alias(member)
                        if mr is None:
                            continue
                        anchor = getattr(mr, "path", None) or f"{target.path}.{name}"
                        html_parts.append(render_object(mr, anchor, 3, plan.route, crossrefs, missing, inherited=True))
                else:
                    for name, member in own_public_members(target):
                        mr = resolve_alias(member)
                        if mr is None:
                            continue
                        anchor = getattr(mr, "path", None) or f"{target.path}.{name}"
                        html_parts.append(render_object(mr, anchor, 3, plan.route, crossrefs, missing, inherited=True))
            else:
                anchor = getattr(target, "path", None) or path
                html_parts.append(render_object(target, anchor, 3, plan.route, crossrefs, missing, inherited=True))
            blocks.append(("api", "".join(html_parts)))
    # Replace directives with tokens so prose headings are processed without touching API headings.
    md_parts = []
    api_html = []
    for kind, content in blocks:
        if kind == "md":
            md_parts.append(content)
        else:
            token = f"NIFTAPIBLOCK{len(api_html)}X"
            api_html.append(content)
            md_parts.append(f"\n\n{token}\n\n")
    md_text = "\n\n".join(x for x in md_parts if x is not None)
    # resolve crossrefs in prose
    md_text = CROSSREF_RE.sub(lambda m: (
        f"[{m.group(1)}]({crossrefs[m.group(2)]['route']}#{crossrefs[m.group(2)]['id']})"
        if m.group(2) in crossrefs else (missing.append(m.group(2)) or m.group(1))
    ), md_text)
    prose_html = markdown_to_html(md_text)
    prose_html, headings = process_headings(prose_html)
    for idx, block_html in enumerate(api_html):
        token = f"NIFTAPIBLOCK{idx}X"
        prose_html = prose_html.replace(f"<p>{token}</p>", block_html).replace(token, block_html)
    prose_html = dedupe_ids(prose_html)
    # collect all headings from final HTML for TOC/search
    all_headings = []
    for m in re.finditer(r"<h([2-6])[^>]*id=\"([^\"]+)\"[^>]*>(.*?)</h\1>", prose_html, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip()
        all_headings.append({"depth": int(m.group(1)), "id": m.group(2), "text": text})
    prose_html = rewrite_html_links(prose_html, plan.rel, "en", None, cfg.MODE, cfg.BASE, cfg.LOCALES)
    desc = ""
    plain = extract_plain_text(prose_html)
    desc = re.sub(r"\s+", " ", plain)[:180].strip()
    return {"title": plan.title, "description": desc, "body": prose_html, "headings": all_headings, "missing_crossrefs": sorted(set(missing))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    t0 = time.perf_counter()
    API.mkdir(parents=True, exist_ok=True)
    PAGES.mkdir(parents=True, exist_ok=True)
    CURRENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE_PATH.read_text()) if STATE_PATH.exists() else {}
    pages_state = state.get("pages", {})
    root = griffe.load("agents", search_paths=[str(cfg.SRC_ROOT)], docstring_parser="google", resolve_aliases=True, resolve_external=True, allow_inspection=False)
    ref_files = sorted((DOCS / "ref").rglob("*.md"))
    rels = [p.relative_to(DOCS).as_posix() for p in ref_files]
    plans = []
    for rel in rels:
        try:
            plans.append(build_plan(rel, root))
        except Exception as e:
            print(f"plan failed {rel}: {e}", file=sys.stderr)
    # Build crossref mapping (first published page wins)
    crossrefs = {}
    for plan in plans:
        for path, anchor, route in plan.entries:
            if path and path not in crossrefs:
                crossrefs[path] = {"route": route, "id": anchor}
    # Augment with re-export alias paths (agents.Agent, agents.run.RunConfig.field, ...).
    visited = set()
    alias_prefixes = {}

    def visit(mod):
        mp = getattr(mod, "path", None)
        if not mp or mp in visited:
            return
        visited.add(mp)
        for name, member in list(getattr(mod, "members", {}).items()):
            target = resolve_alias(member)
            if target is None:
                continue
            tp = getattr(target, "path", None)
            if tp:
                alias_prefixes.setdefault(tp, set()).add(mp + "." + name)
            if kind_name(target) == "module" and tp:
                visit(target)

    visit(root)
    original_items = list(crossrefs.items())
    for key, val in original_items:
        parts = key.split(".")
        for i in range(len(parts), 0, -1):
            prefix = ".".join(parts[:i])
            aliases = alias_prefixes.get(prefix)
            if not aliases:
                continue
            for ap in aliases:
                if ap == prefix:
                    continue
                new_key = ap + ("." + ".".join(parts[i:]) if i < len(parts) else "")
                if new_key not in crossrefs:
                    crossrefs[new_key] = val
    crossrefs_text = json.dumps(crossrefs, ensure_ascii=False, separators=(",", ":"))
    crossrefs_hash = sha256_text(crossrefs_text)
    old_crossrefs_hash = state.get("crossrefs_hash")
    write_if_changed(CROSSREFS_PATH, crossrefs_text)
    current = {}
    rendered = 0
    skipped = 0
    warnings_all = {}
    for plan in plans:
        prev = pages_state.get(plan.rel, {})
        body_path = PAGES / (plan.route_name + ".json")
        need = (
            args.force
            or old_crossrefs_hash != crossrefs_hash
            or not body_path.exists()
            or prev.get("ref_hash") != plan.ref_hash
            or prev.get("dep_hash") != plan.dep_hash
        )
        if need:
            data = render_plan(plan, root, crossrefs)
            body_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            write_if_changed(body_path, body_text)
            body_hash = sha256_text(body_text)
            rendered += 1
        else:
            try:
                body_data = json.loads(body_path.read_text())
                body_hash = sha256_text(body_path.read_text())
            except Exception:
                data = render_plan(plan, root, crossrefs)
                body_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                write_if_changed(body_path, body_text)
                body_hash = sha256_text(body_text)
                rendered += 1
        pages_state[plan.rel] = {"ref_hash": plan.ref_hash, "dep_hash": plan.dep_hash, "route_name": plan.route_name, "body_hash": body_hash}
        if plan.warnings:
            warnings_all[plan.rel] = plan.warnings
        current[plan.rel] = {"rel": plan.rel, "route_name": plan.route_name, "route": plan.route,
                             "hash": body_hash, "title": plan.title}
        skipped += 0 if need else 1
    # remove stale pages
    for old_rel in list(pages_state):
        if old_rel not in current:
            rn = pages_state[old_rel].get("route_name")
            if rn:
                try: (PAGES / (rn + ".json")).unlink()
                except FileNotFoundError: pass
            del pages_state[old_rel]
    state = {"pages": pages_state, "crossrefs_hash": crossrefs_hash, "warnings": warnings_all}
    write_if_changed(STATE_PATH, json.dumps(state, ensure_ascii=False, separators=(",", ":")))
    write_if_changed(CURRENT_PATH, json.dumps(current, ensure_ascii=False, separators=(",", ":")))
    result = {"pages": len(current), "rendered": rendered, "skipped": skipped, "crossrefs": len(crossrefs),
              "seconds": round(time.perf_counter() - t0, 3), "warnings": len(warnings_all)}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
