#!/usr/bin/env python3
"""从 wiki 生成知识库工作台 HTML。入库后必须重跑。"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_common import FOLDER_CLUSTER, add_root_arg, parse_topic, resolve_root

SKILL_ROOT = Path(__file__).resolve().parent.parent
SHELL = SKILL_ROOT / "assets" / "graph-shell.html"

LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
RAW_RE = re.compile(r"`((?:\.\./)*raw/[^`]+)`")
META_RE = re.compile(r"^- (类型|更新|来源|阅读|原文链接|公众号|预印本|综述|荟萃|论文)：(.*)$")
TYPE_RANK = {"concept": 0, "analysis": 1, "method": 2, "entity": 3, "source": 4, "overview": 5}
TYPE_NAME = {
    "concept": "概念",
    "entity": "实体",
    "source": "资料",
    "method": "精读",
    "analysis": "综合",
    "overview": "总览",
}


def clean_raw(paths: list[str]) -> list[str]:
    out = []
    seen = set()
    for raw in paths:
        path = raw.replace("\\", "/")
        while path.startswith("../"):
            path = path[3:]
        if path not in seen:
            seen.add(path)
            out.append(path)
    return out


def normalize_href(href: str, page_rel: str) -> str:
    href = href.split("#", 1)[0].strip()
    if not href or href.startswith(("http://", "https://", "mailto:")):
        return href
    href = href.replace("\\", "/")
    if "/wiki/" in href:
        href = "wiki/" + href.split("/wiki/", 1)[1]
    elif href.startswith("wiki/"):
        pass
    else:
        base = Path(page_rel).parent
        href = (base / href).as_posix()
        while href.startswith("./"):
            href = href[2:]
    return href


def cluster_of(path: Path, wiki: Path, topic: dict) -> str:
    stem = path.stem
    mapping = topic["mapping"]
    if stem in mapping:
        return mapping[stem]
    folder = "overview" if path.parent == wiki else path.parent.name
    default = FOLDER_CLUSTER.get(folder, "source")
    ids = {c["id"] for c in topic["clusters"]}
    if default in ids:
        return default
    if folder == "overview" and "hub" in ids:
        return "hub"
    return next((c["id"] for c in topic["clusters"] if c["id"] != "hub"), "source")


def first_paragraph(body: str) -> str:
    chunks = []
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|") or s.startswith("- 类型") or s.startswith("- 更新") or s.startswith("- 来源"):
            if chunks:
                break
            continue
        if s.startswith("- ") and not chunks:
            continue
        chunks.append(s)
        if len("".join(chunks)) > 80:
            break
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", " ".join(chunks))
    text = re.sub(r"[`*]", "", text)
    return text[:180]


def md_inline(text: str, id_by_href: dict[str, str]) -> str:
    text = html.escape(text)

    def link_sub(m: re.Match[str]) -> str:
        label, href = m.group(1), m.group(2)
        node_id = id_by_href.get(href) or id_by_href.get(normalize_href(href, "wiki/overview.md"))
        if node_id:
            return f'<a href="#{html.escape(node_id)}" data-node="{html.escape(node_id)}">{label}</a>'
        if href.startswith("http://") or href.startswith("https://"):
            return f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{label}</a>'
        return label

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_sub, text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return text


def md_to_html(md: str, id_by_href: dict[str, str]) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    in_ul = in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            close_lists()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            i += 1
            continue
        if re.match(r"^\|.+\|$", line.strip()) and i + 1 < len(lines) and re.match(r"^\|[-:| ]+\|$", lines[i + 1].strip()):
            close_lists()
            rows = []
            while i < len(lines) and re.match(r"^\|.+\|$", lines[i].strip()):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], rows[2:]
            thead = "".join(f"<th>{md_inline(c, id_by_href)}</th>" for c in head)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{md_inline(c, id_by_href)}</td>" for c in row) + "</tr>"
                for row in body
            )
            out.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>")
            continue
        if line.startswith("# "):
            close_lists()
            out.append(f"<h1>{md_inline(line[2:].strip(), id_by_href)}</h1>")
        elif line.startswith("## "):
            close_lists()
            out.append(f"<h2>{md_inline(line[3:].strip(), id_by_href)}</h2>")
        elif line.startswith("### "):
            close_lists()
            out.append(f"<h3>{md_inline(line[4:].strip(), id_by_href)}</h3>")
        elif re.match(r"^[-*] ", line):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{md_inline(line[2:].strip(), id_by_href)}</li>")
        elif re.match(r"^\d+\. ", line):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{md_inline(re.sub(r'^\d+\. ', '', line).strip(), id_by_href)}</li>")
        elif not line.strip():
            close_lists()
        else:
            close_lists()
            out.append(f"<p>{md_inline(line.strip(), id_by_href)}</p>")
        i += 1
    close_lists()
    return "\n".join(out)


def file_count(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for item in path.rglob("*") if item.is_file() and item.name not in {".DS_Store", ".gitkeep"})


def folder_of(path: Path, wiki: Path) -> str:
    if path.parent == wiki:
        return "overview"
    return path.parent.name


def load_pages(root: Path, topic: dict) -> list[dict]:
    wiki = root / "wiki"
    pages = []
    if not wiki.exists():
        return pages
    for path in sorted(wiki.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        title = path.stem
        meta = {}
        body_lines = []
        for idx, line in enumerate(text.splitlines()):
            if idx == 0 and line.startswith("# "):
                title = line[2:].strip()
                continue
            m = META_RE.match(line)
            if m and idx < 12:
                meta[m.group(1)] = m.group(2).strip()
                continue
            body_lines.append(line)
        body = "\n".join(body_lines).strip()
        typ = meta.get("类型", path.parent.name)
        hrefs = []
        for _, href in LINK_RE.findall(text):
            hrefs.append(normalize_href(href, rel))
        pages.append(
            {
                "id": rel.replace("/", "--").replace(".md", ""),
                "path": rel,
                "href": rel,
                "title": title,
                "type": typ,
                "folder": folder_of(path, wiki),
                "cluster": cluster_of(path, wiki, topic),
                "updated": meta.get("更新", ""),
                "source": meta.get("来源", ""),
                "summary": first_paragraph(body) or title,
                "body_md": body,
                "raw": RAW_RE.findall(text),
                "out_hrefs": hrefs,
            }
        )
    return pages


def framework_payload(root: Path, nodes: list[dict], topic: dict, root_node: str) -> dict:
    wiki_folders = [
        ("overview", "总览", "当前判断"),
        ("concepts", "概念", "知识点专页"),
        ("entities", "实体", "机构、工具、论文方法"),
        ("methods", "精读", "论文方法笔记"),
        ("analyses", "综合", "跨资料判断"),
        ("sources", "资料摘要", "每份 raw 一页"),
    ]
    folder_counts = defaultdict(int)
    type_counts = defaultdict(int)
    for node in nodes:
        folder_counts[node["folder"]] += 1
        type_counts[node["type"]] += 1
    raw_root = root / "raw"
    raw_items = []
    labels = {
        "articles": ("推文与文章", "原文只读"),
        "courses": ("课程与幻灯", "学习材料在此"),
        "papers": ("论文", "数字以 PDF 为准"),
        "notes": ("笔记原文", "自己的笔记"),
        "internal": ("内部材料", "已归档，不改写"),
        "assets": ("附件", "图片与附件"),
    }
    if raw_root.exists():
        for child in sorted(p for p in raw_root.iterdir() if p.is_dir()):
            title, note = labels.get(child.name, (child.name, "原文只读"))
            raw_items.append(
                {
                    "id": child.name,
                    "title": title,
                    "path": f"raw/{child.name}",
                    "count": file_count(child),
                    "note": note,
                }
            )
    chain_node = root_node
    if topic["chain_page"]:
        for node in nodes:
            if node["title"] == topic["chain_page"] or Path(node["path"]).stem == topic["chain_page"]:
                chain_node = node["id"]
                break
    return {
        "raw": raw_items,
        "wiki": [
            {
                "id": fid,
                "title": title,
                "path": f"wiki/{fid}" if fid != "overview" else "wiki/overview.md",
                "count": folder_counts[fid],
                "note": note,
            }
            for fid, title, note in wiki_folders
        ],
        "schema": [
            {"id": "agents", "title": "AGENTS.md", "path": "AGENTS.md", "note": "入库、提问、体检"},
            {"id": "index", "title": "index.md", "path": "index.md", "note": "内容目录"},
            {"id": "topic", "title": "TOPIC.md", "path": "TOPIC.md", "note": "标题、分支、边界"},
            {"id": "log", "title": "log.md", "path": "log.md", "note": "只追加的时间线"},
        ],
        "chain": {"node": chain_node, "steps": topic["chain_steps"]},
        "types": dict(type_counts),
    }


def related_groups(node: dict, by_id: dict[str, dict]) -> list[dict]:
    rel_ids = list(dict.fromkeys(node["related"] + node["inbound"]))
    groups: dict[str, list[dict]] = defaultdict(list)
    for rid in rel_ids:
        other = by_id.get(rid)
        if not other or rid == node["id"]:
            continue
        groups[other["type"]].append(other)
    children = []
    for typ in ("concept", "analysis", "method", "entity", "source", "overview"):
        items = groups.get(typ) or []
        if not items:
            continue
        items = sorted(items, key=lambda n: n["title"])
        children.append(
            {
                "id": f"{node['id']}::group::{typ}",
                "title": f"{TYPE_NAME[typ]} · {len(items)}",
                "kind": "group",
                "children": [
                    {
                        "id": f"{node['id']}::rel::{item['id']}",
                        "node": item["id"],
                        "title": item["title"],
                        "kind": item["type"],
                        "leaf": True,
                        "children": [],
                    }
                    for item in items
                ],
            }
        )
    return children


def mind_payload(nodes: list[dict], topic: dict, root_node: str) -> dict:
    by_id = {n["id"]: n for n in nodes}
    by_cluster: dict[str, list[dict]] = defaultdict(list)
    for node in nodes:
        if node["cluster"] != "hub":
            by_cluster[node["cluster"]].append(node)
    concept_clusters = {
        c["id"]
        for c in topic["clusters"]
        if c["id"] not in {"hub", "source", "entity", "method"}
    }
    branches = []
    for cluster in topic["clusters"]:
        cid = cluster["id"]
        if cid == "hub":
            continue
        members = sorted(
            by_cluster[cid],
            key=lambda n: (0 if n["title"] == topic["root_concept"] else 1, TYPE_RANK.get(n["type"], 9), n["title"]),
        )
        children = []

        def page_item(member: dict) -> dict:
            return {
                "id": member["id"],
                "node": member["id"],
                "title": member["title"],
                "kind": member["type"],
                "children": related_groups(member, by_id),
            }

        if cid in concept_clusters:
            heads = [m for m in members if m["type"] in {"concept", "analysis"}]
            rest = [m for m in members if m["type"] not in {"concept", "analysis"}]
            children.extend(page_item(m) for m in heads)
            if rest:
                children.append(
                    {
                        "id": f"cluster-{cid}::more",
                        "title": f"本支其他页 · {len(rest)}",
                        "kind": "group",
                        "children": [page_item(m) for m in rest],
                    }
                )
        else:
            children = [page_item(m) for m in members]
        branches.append(
            {
                "id": f"cluster-{cid}",
                "title": cluster["title"],
                "blurb": cluster["blurb"],
                "kind": "cluster",
                "cluster": cid,
                "count": len(members),
                "defaultOpen": cid in concept_clusters,
                "children": children,
            }
        )
    return {
        "id": "root",
        "node": root_node,
        "title": topic["title"],
        "kind": "root",
        "defaultOpen": True,
        "children": branches,
    }


def find_root_node(nodes: list[dict], topic: dict) -> str:
    for node in nodes:
        if node["title"] == topic["root_concept"] or Path(node["path"]).stem == topic["root_concept"]:
            return node["id"]
    for node in nodes:
        if node["type"] == "overview":
            return node["id"]
    return nodes[0]["id"] if nodes else "wiki--overview"


def build(root: Path) -> dict:
    topic = parse_topic(root)
    pages = load_pages(root, topic)
    id_by_href = {p["href"]: p["id"] for p in pages}
    inbound = defaultdict(list)
    nodes = []
    edges = []
    seen_edges = set()
    for p in pages:
        html_body = md_to_html(p["body_md"], id_by_href)
        related = []
        for href in p["out_hrefs"]:
            tid = id_by_href.get(href)
            if not tid or tid == p["id"]:
                continue
            related.append(tid)
            key = (p["id"], tid)
            if key not in seen_edges:
                seen_edges.add(key)
                edges.append({"from": p["id"], "to": tid})
            inbound[tid].append(p["id"])
        nodes.append(
            {
                "id": p["id"],
                "path": p["path"],
                "href": p["href"],
                "title": p["title"],
                "type": p["type"],
                "folder": p["folder"],
                "cluster": p["cluster"],
                "updated": p["updated"],
                "source": p["source"],
                "summary": p["summary"],
                "html": html_body,
                "raw": clean_raw(p["raw"]),
                "related": related,
            }
        )
    by_id = {n["id"]: n for n in nodes}
    for n in nodes:
        n["inbound"] = inbound.get(n["id"], [])
        n["related"] = [rid for rid in dict.fromkeys(n["related"]) if rid in by_id]
        n["inbound"] = [rid for rid in dict.fromkeys(n["inbound"]) if rid in by_id]
    type_counts = defaultdict(int)
    cluster_counts = defaultdict(int)
    for n in nodes:
        type_counts[n["type"]] += 1
        cluster_counts[n["cluster"]] += 1
    cluster_edges = []
    seen_ce = set()
    for edge in edges:
        a = by_id[edge["from"]]["cluster"]
        b = by_id[edge["to"]]["cluster"]
        if a == b:
            continue
        key = tuple(sorted((a, b)))
        if key not in seen_ce:
            seen_ce.add(key)
            cluster_edges.append({"from": a, "to": b})
    concept_links = []
    seen_cl = set()
    for n in nodes:
        if n["type"] != "concept":
            continue
        for rid in n["related"] + n["inbound"]:
            other = by_id.get(rid)
            if not other or other["type"] != "concept" or rid == n["id"]:
                continue
            key = tuple(sorted((n["id"], rid)))
            if key not in seen_cl:
                seen_cl.add(key)
                concept_links.append({"from": key[0], "to": key[1]})
    root_node = find_root_node(nodes, topic)
    left = [c["id"] for c in topic["clusters"] if c["id"] != "hub" and c.get("side") != "right"]
    right = [c["id"] for c in topic["clusters"] if c["id"] != "hub" and c.get("side") == "right"]
    return {
        "generated": date.today().isoformat(),
        "topic": {
            "title": topic["title"],
            "workbench": topic["workbench"],
            "root_concept": topic["root_concept"],
            "root_node": root_node,
            "boundary": topic["boundary"],
            "left": left,
            "right": right,
        },
        "counts": {
            "pages": len(nodes),
            "edges": len(edges),
            "concept": type_counts["concept"],
            "entity": type_counts["entity"],
            "source": type_counts["source"],
            "method": type_counts["method"],
            "analysis": type_counts["analysis"],
            "concept_links": len(concept_links),
        },
        "clusters": [
            {"id": c["id"], "title": c["title"], "blurb": c["blurb"], "count": cluster_counts[c["id"]]}
            for c in topic["clusters"]
        ],
        "cluster_edges": cluster_edges,
        "concept_links": concept_links,
        "framework": framework_payload(root, nodes, topic, root_node),
        "mind": mind_payload(nodes, topic, root_node),
        "nodes": nodes,
        "edges": edges,
        "colors": topic["colors"],
    }


def css_vars(colors: dict[str, str]) -> str:
    mapping = {
        "--ink": colors["ink"],
        "--muted": colors["secondary"],
        "--paper": colors["neutral"],
        "--panel": colors["surface-deep"],
        "--line": colors["line"],
        "--node-line": colors["node-line"],
        "--accent": colors["primary"],
        "--accent-soft": colors["surface-deep"],
        "--pink": colors["connector"],
        "--concept": colors["primary"],
        "--source": colors["secondary"],
        "--entity": colors["tertiary"],
        "--method": colors["tertiary"],
        "--analysis": colors["analysis"],
        "--chip": colors["surface"],
        "--white": colors["surface"],
        "--green-soft": colors["green-soft"],
    }
    return "\n".join(f"  {key}: {value};" for key, value in mapping.items())


def main() -> None:
    parser = argparse.ArgumentParser(description="生成知识网络工作台")
    add_root_arg(parser)
    args = parser.parse_args()
    root = resolve_root(args.root)
    if not SHELL.exists():
        raise SystemExit(f"缺少工作台模板：{SHELL}")
    data = build(root)
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    html_text = SHELL.read_text(encoding="utf-8")
    html_text = html_text.replace("__TITLE__", html.escape(data["topic"]["workbench"]))
    html_text = html_text.replace("__CSS_VARS__", css_vars(data["colors"]))
    html_text = html_text.replace("__DATA__", payload)
    out = root / "知识网络.html"
    out.write_text(html_text, encoding="utf-8")
    print(
        f"wrote {out} pages={data['counts']['pages']} edges={data['counts']['edges']} "
        f"concepts={data['counts']['concept']} concept_links={data['counts']['concept_links']}"
    )


if __name__ == "__main__":
    main()
