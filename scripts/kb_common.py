#!/usr/bin/env python3
"""learn-wiki 共用：定位库根、读 TOPIC.md 和 DESIGN.md。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

DEFAULT_COLORS = {
    "primary": "#8F4E62",
    "on-primary": "#FFFFFF",
    "secondary": "#6F6762",
    "tertiary": "#4F6B5E",
    "neutral": "#FAF6F5",
    "surface": "#FFFCFA",
    "surface-deep": "#F4E4E7",
    "ink": "#403A38",
    "line": "#E8D6DB",
    "node-line": "#7A6268",
    "connector": "#A85A70",
    "analysis": "#9A5670",
    "green-soft": "#E8EFE9",
}

DEFAULT_CLUSTERS = [
    {"id": "hub", "title": "总览", "blurb": "当前判断", "side": "center"},
    {"id": "concept", "title": "概念", "blurb": "知识点专页", "side": "left"},
    {"id": "analysis", "title": "综合", "blurb": "跨资料判断", "side": "left"},
    {"id": "entity", "title": "实体", "blurb": "人、机构、工具", "side": "left"},
    {"id": "method", "title": "精读", "blurb": "方法笔记", "side": "right"},
    {"id": "source", "title": "资料", "blurb": "每份资料一页摘要", "side": "right"},
]

FOLDER_CLUSTER = {
    "overview": "hub",
    "concepts": "concept",
    "entities": "entity",
    "methods": "method",
    "analyses": "analysis",
    "sources": "source",
}

META_LINE = re.compile(r"^- ([^：:]+)[：:]\s*(.*)$")
COLOR_LINE = re.compile(r'^\s{2}([A-Za-z0-9_-]+):\s*"([^"]+)"\s*$')


def add_root_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", required=True, help="topic 知识库根目录")


def resolve_root(raw: str) -> Path:
    root = Path(raw).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"库根不存在：{root}")
    return root


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def parse_front_colors(text: str) -> dict[str, str]:
    colors = dict(DEFAULT_COLORS)
    if not text.startswith("---"):
        return colors
    end = text.find("\n---", 3)
    block = text[3:end] if end != -1 else text[3:]
    in_colors = False
    for line in block.splitlines():
        if line.strip() == "colors:":
            in_colors = True
            continue
        if in_colors:
            if line and not line.startswith(" "):
                break
            m = COLOR_LINE.match(line)
            if m:
                colors[m.group(1)] = m.group(2)
    return colors


def _split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_topic(root: Path) -> dict:
    text = read_text(root / "TOPIC.md")
    title = root.name
    root_concept = ""
    workbench = ""
    boundary = ""
    clusters: list[dict] = []
    mapping: dict[str, str] = {}
    chain_steps: list[str] = []
    chain_page = ""
    section = ""

    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip() or title
            continue
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        meta = META_LINE.match(line)
        if meta and section == "":
            key, value = meta.group(1).strip(), meta.group(2).strip()
            if key in {"标题", "title"}:
                title = value or title
            elif key in {"根概念", "root"}:
                root_concept = value
            elif key in {"工作台", "workbench"}:
                workbench = value
            elif key in {"边界", "boundary"}:
                boundary = value
            elif key in {"主链页", "chain_page"}:
                chain_page = value
            continue
        if section in {"分支", "clusters"} and line.startswith("|") and "---" not in line:
            cells = _split_row(line)
            if not cells or cells[0] in {"id", "ID"}:
                continue
            if len(cells) >= 2:
                clusters.append(
                    {
                        "id": cells[0],
                        "title": cells[1],
                        "blurb": cells[2] if len(cells) > 2 else "",
                        "side": cells[3] if len(cells) > 3 and cells[3] else "left",
                    }
                )
            continue
        if section in {"归属", "mapping"} and line.startswith("|") and "---" not in line:
            cells = _split_row(line)
            if not cells or cells[0] in {"页名", "stem", "页面"}:
                continue
            if len(cells) >= 2:
                mapping[cells[0]] = cells[1]
            continue
        if section in {"主链", "chain"}:
            item = line.strip()
            if item.startswith(("- ", "* ")):
                chain_steps.append(item[2:].strip())
            elif re.match(r"^\d+\.\s+", item):
                chain_steps.append(re.sub(r"^\d+\.\s+", "", item))

    if not clusters:
        clusters = [dict(item) for item in DEFAULT_CLUSTERS]
    elif not any(c["id"] == "hub" for c in clusters):
        clusters = [{"id": "hub", "title": "总览", "blurb": "当前判断", "side": "center"}] + clusters

    if not workbench:
        workbench = f"{title}工作台" if not title.endswith("工作台") else title
    if not root_concept:
        root_concept = title.replace("知识库", "").strip() or title

    colors = parse_front_colors(read_text(root / "DESIGN.md"))
    return {
        "title": title,
        "workbench": workbench,
        "root_concept": root_concept,
        "boundary": boundary,
        "clusters": clusters,
        "mapping": mapping,
        "chain_steps": chain_steps,
        "chain_page": chain_page,
        "colors": colors,
    }


def cluster_ids(topic: dict) -> set[str]:
    return {c["id"] for c in topic["clusters"]}
