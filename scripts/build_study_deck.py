#!/usr/bin/env python3
"""从 wiki 生成学习汇报 HTML。正文按当前库来写，交互壳通用。"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_common import add_root_arg, parse_topic, resolve_root

SKILL_ROOT = Path(__file__).resolve().parent.parent
SHELL = SKILL_ROOT / "assets" / "study-deck-shell.html"
DEFAULT_PORT = 8769


def wiki_pages(root: Path, folder: str) -> list[Path]:
    path = root / "wiki" / folder
    if not path.exists():
        return []
    return sorted(path.glob("*.md"))


def order_concepts(concepts: list[Path], topic: dict) -> list[Path]:
    order_text = " ".join(topic.get("learn_order") or [])
    root_name = topic.get("root_concept") or ""

    def rank(path: Path) -> tuple:
        title = page_title(path)
        stem = path.stem
        if stem == root_name or title == root_name:
            return (0, 0, title)
        pos = order_text.find(title)
        if pos < 0:
            pos = order_text.find(stem)
        if pos >= 0:
            return (1, pos, title)
        return (2, 0, title)

    return sorted(concepts, key=rank)


def page_title(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def page_paras(path: Path) -> list[str]:
    paras = []
    buf = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            if buf:
                paras.append(" ".join(buf))
                buf = []
            continue
        if s.startswith("#") or s.startswith("- 类型") or s.startswith("- 更新") or s.startswith("- 来源"):
            continue
        if s.startswith("|"):
            continue
        buf.append(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s.lstrip("- ").strip()))
    if buf:
        paras.append(" ".join(buf))
    return [p for p in paras if p]


def md_links(path: Path, root: Path) -> str:
    rel = path.relative_to(root).as_posix()
    return f'<p class="wiki">继续读 <a href="{html.escape(rel)}">{html.escape(rel)}</a></p>'


def cards(paras: list[str]) -> str:
    if not paras:
        return "<p class='bridge'>这一页还没有正文。</p>"
    if len(paras) == 1:
        return f"<p class='bridge'>{html.escape(paras[0])}</p>"
    items = "".join(
        f"<div class='card'><h3>{html.escape(p[:18])}{'…' if len(p) > 18 else ''}</h3><p>{html.escape(p)}</p></div>"
        for p in paras[:6]
    )
    cls = "grid2" if len(paras) <= 4 else "grid3"
    return f"<div class='{cls}'>{items}</div>"


def build_slides(root: Path, topic: dict) -> list[dict]:
    overview = root / "wiki" / "overview.md"
    concepts = order_concepts(wiki_pages(root, "concepts"), topic)
    sources = wiki_pages(root, "sources")
    slides = []
    cover_paras = page_paras(overview) if overview.exists() else [topic["title"]]
    slides.append(
        {
            "id": "cover",
            "section": "开篇",
            "title": "学习汇报",
            "cover": True,
            "html": (
                "<div class='cover'><div>"
                f"<p class='kicker'>{html.escape(topic['title'])}知识库</p>"
                f"<h1>先看{html.escape(topic['root_concept'])}是什么，<br>再按页往下读</h1>"
                f"<p class='sub'>{html.escape(cover_paras[0] if cover_paras else topic['title'])}</p>"
                "<p class='wiki'>继续读 <a href='wiki/overview.md'>wiki/overview.md</a></p>"
                "</div><div>"
                f"<div class='card kpi'><b>{len(concepts)}</b><span>概念页</span></div>"
                f"<div class='card kpi' style='margin-top:10px'><b>{len(sources)}</b><span>资料摘要</span></div>"
                "</div></div>"
            ),
        }
    )
    order = topic.get("learn_order") or []
    slides.append(
        {
            "id": "order",
            "section": "开篇",
            "title": "学习顺序",
            "html": (
                "<p class='bridge'>按库里写下的顺序读。每一页先回答这是什么，再进入下一页。</p>"
                + (
                    "<div class='road'>"
                    + "".join(
                        f"<div class='step'><b>{i}</b><span>{html.escape(step)}</span></div>"
                        for i, step in enumerate(order[:4], 1)
                    )
                    + "</div>"
                    if order
                    else ""
                )
                + cards(cover_paras)
                + (md_links(overview, root) if overview.exists() else "")
            ),
        }
    )
    if topic.get("chain_steps"):
        slides.append(
            {
                "id": "chain",
                "section": "开篇",
                "title": "主链",
                "html": "<div class='road'>"
                + "".join(
                    f"<div class='step'><b>{i}</b><span>{html.escape(step)}</span></div>"
                    for i, step in enumerate(topic["chain_steps"], 1)
                )
                + "</div><p class='src'>主链步骤来自 TOPIC.md。</p>",
            }
        )
    for path in concepts:
        paras = page_paras(path)
        slides.append(
            {
                "id": "c-" + path.stem,
                "section": "概念",
                "title": page_title(path),
                "html": cards(paras) + md_links(path, root) + f"<p class='src'>依据 wiki 概念页，数字回 raw 核对。</p>",
            }
        )
    for path in sources:
        paras = page_paras(path)
        slides.append(
            {
                "id": "s-" + path.stem,
                "section": "资料",
                "title": page_title(path),
                "html": cards(paras) + md_links(path, root),
            }
        )
    return slides


def parse_learn_order(root: Path) -> list[str]:
    text = (root / "TOPIC.md").read_text(encoding="utf-8") if (root / "TOPIC.md").exists() else ""
    steps = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("## "):
            in_section = line[3:].strip() in {"学习顺序", "learn"}
            continue
        if in_section:
            item = line.strip()
            if item.startswith(("- ", "* ")):
                steps.append(item[2:].strip())
            elif re.match(r"^\d+\.\s+", item):
                steps.append(re.sub(r"^\d+\.\s+", "", item))
    return steps


def main() -> None:
    parser = argparse.ArgumentParser(description="生成学习汇报 HTML")
    add_root_arg(parser)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--out", default="汇报_学习.html")
    args = parser.parse_args()
    root = resolve_root(args.root)
    if not SHELL.exists():
        raise SystemExit(f"缺少学习汇报壳：{SHELL}")
    topic = parse_topic(root)
    topic["learn_order"] = parse_learn_order(root)
    slides = build_slides(root, topic)
    study = {
        "title": topic["title"] + "学习汇报",
        "port": args.port,
        "store": "learn-wiki-" + re.sub(r"[^a-zA-Z0-9]+", "-", root.name),
    }
    html_text = SHELL.read_text(encoding="utf-8")
    html_text = html_text.replace("__TITLE__", html.escape(study["title"]))
    html_text = html_text.replace("__STUDY__", json.dumps(study, ensure_ascii=False))
    html_text = html_text.replace("__SLIDES__", json.dumps(slides, ensure_ascii=False).replace("<", "\\u003c"))
    out = root / args.out
    out.write_text(html_text, encoding="utf-8")
    print(f"wrote {out} slides={len(slides)}")


if __name__ == "__main__":
    main()
