#!/usr/bin/env python3
"""从 wiki 与 raw 正文生成问答索引。入库后若正文有变，重跑本脚本。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_common import add_root_arg, resolve_root

LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
CODE_RE = re.compile(r"`([^`]+)`")
HEAD_RE = re.compile(r"^#+\s+")
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}")


def strip_md(text: str) -> str:
    text = LINK_RE.sub(r"\1", text)
    text = CODE_RE.sub(r"\1", text)
    text = text.replace("**", "").replace("__", "")
    text = HEAD_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def page_type(root: Path, path: Path) -> str:
    parts = path.relative_to(root).parts
    if parts[0] == "wiki":
        if len(parts) == 2:
            return "overview"
        return {
            "concepts": "concept",
            "sources": "source",
            "entities": "entity",
            "methods": "method",
            "analyses": "analysis",
        }.get(parts[1], "wiki")
    if parts[0] == "raw":
        return "raw"
    return "note"


def split_paras(text: str) -> list[str]:
    paras: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if not buf:
            return
        chunk = strip_md(" ".join(buf))
        if chunk.startswith(("类型：", "更新：", "来源：", "相关：", "相关:")):
            buf.clear()
            return
        if len(chunk) >= 12:
            paras.append(chunk)
        buf.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            flush()
            continue
        if TABLE_SEP_RE.match(line):
            continue
        if line.startswith("|"):
            flush()
            cells = [strip_md(c) for c in line.strip("|").split("|")]
            cells = [c for c in cells if c]
            if cells:
                paras.append("；".join(cells))
            continue
        if line.startswith("#"):
            flush()
            continue
        if line.startswith(("- ", "* ")):
            flush()
            item = strip_md(line[2:])
            if item.startswith(("类型：", "更新：", "来源：", "阅读：", "原文链接：", "对照：", "论文：", "代码：")):
                continue
            if len(item) >= 8:
                paras.append(item)
            continue
        buf.append(line)
    flush()
    return paras


def markdown_files(root: Path) -> list[Path]:
    files: list[Path] = []
    wiki = root / "wiki"
    if wiki.exists():
        files.extend(sorted(wiki.rglob("*.md")))
    raw = root / "raw"
    if raw.exists():
        files.extend(sorted(p for p in raw.rglob("*.md") if p.is_file()))
        files.extend(sorted(p for p in raw.rglob("*.txt") if p.is_file()))
    for name in ("index.md", "README.md", "AGENTS.md", "log.md", "TOPIC.md"):
        path = root / name
        if path.exists():
            files.append(path)
    seen = set()
    out = []
    for path in files:
        if path in seen:
            continue
        seen.add(path)
        out.append(path)
    return out


def collect(root: Path) -> list[dict]:
    pages = []
    for path in markdown_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        title = path.stem
        for line in text.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
        paras = split_paras(text)
        pages.append(
            {
                "path": rel,
                "title": title,
                "type": page_type(root, path),
                "paras": paras[:80],
                "text": " ".join(paras)[:12000],
            }
        )
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description="生成问答索引")
    add_root_arg(parser)
    args = parser.parse_args()
    root = resolve_root(args.root)
    pages = collect(root)
    payload = {
        "updated": date.today().isoformat(),
        "count": len(pages),
        "pages": pages,
    }
    raw = json.dumps(payload, ensure_ascii=False)
    (root / "qa_index.json").write_text(raw, encoding="utf-8")
    (root / "qa_index.js").write_text("window.QA_INDEX = " + raw + ";\n", encoding="utf-8")
    md_pages = {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in markdown_files(root)
        if path.suffix == ".md"
    }
    (root / "md_pages.js").write_text(
        "window.MD_PAGES = " + json.dumps(md_pages, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"wrote qa_index.json, qa_index.js and md_pages.js: {len(pages)} pages")


if __name__ == "__main__":
    main()
