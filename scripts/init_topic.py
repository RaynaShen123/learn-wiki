#!/usr/bin/env python3
"""新建一份 topic 知识库骨架。已存在的库不覆盖。"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
DESIGN_TEMPLATE = SKILL_ROOT / "assets" / "DESIGN.template.md"

RAW_DIRS = ("articles", "courses", "papers", "notes", "internal", "assets")
WIKI_DIRS = ("sources", "concepts", "entities", "methods", "analyses")


def write_new(path: Path, text: str) -> None:
    if path.exists():
        raise SystemExit(f"已存在，停止以免覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def agents_md(title: str) -> str:
    return f"""# {title} · Schema

本目录是「{title}」知识库。按 learn-wiki 方法维护：原始资料只读，wiki 由模型写，本文件规定怎么写。

人和模型的分工：

- 人：选资料、决定读什么、提问、判断哪些结论可以留下。
- 模型：摘要、交叉引用、更新概念页和实体页、记账、体检。

通用流程以 learn-wiki skill 为准。本文件只保留本库路径和边界。

## 三层

| 层 | 路径 | 谁写 | 规则 |
|---|---|---|---|
| Raw | `raw/` | 人放入 | 只读。模型可以读、可以引用，不改原文 |
| Wiki | `wiki/` | 模型 | 摘要、概念、实体、方法笔记、综合分析 |
| Schema | `AGENTS.md` | 人和模型一起改 | 目录约定、页面格式、ingest / query / lint |

导航：先读 `index.md`。做过什么记在 `log.md`。本库标题、分支和边界见 `TOPIC.md`。

## 页面格式

wiki 页开头：

```markdown
# 标题

- 类型：concept | entity | source | method | analysis | overview
- 更新：YYYY-MM-DD
- 来源：相对路径，可多条
```

- 先写这件事是什么。
- 关键说法标注来源。数字没有原文核对的，标成「声称」或「待核对」。
- 链接从库根写起，例如 `wiki/concepts/示例.md`。

## Ingest / Query / Lint

按 learn-wiki 的 references 执行。入库或改动 wiki 关联后，重跑工作台和问答索引。

## 边界

见 `TOPIC.md`。未经明确要求，不把本库结论写进其他项目文档。
"""


def topic_md(title: str, root_concept: str) -> str:
    today = date.today().isoformat()
    return f"""# {title}

- 标题：{title}
- 根概念：{root_concept}
- 工作台：{title}工作台
- 更新：{today}
- 边界：本库只积累该 topic 的学习判断。

## 分支

未填分支表时，工作台按 wiki 类型自动分支：概念、综合、实体、精读、资料。

| id | 标题 | 说明 | 侧 |
|---|---|---|---|
| hub | 总览 | 当前判断 | center |
| concept | 概念 | 知识点专页 | left |
| analysis | 综合 | 跨资料判断 | left |
| entity | 实体 | 人、机构、工具 | left |
| method | 精读 | 方法笔记 | right |
| source | 资料 | 每份资料一页摘要 | right |

## 归属

有需要时，把页面文件名（不含 .md）指到某个分支 id。

| 页名 | 分支 |
|---|---|

## 主链

可选。有步骤时，工作台逻辑图会画出主链。

## 学习顺序

1. 先读总览
2. 再读根概念
3. 再按分支往下读
"""


def overview_md(title: str, root_concept: str) -> str:
    today = date.today().isoformat()
    return f"""# {title}总览

- 类型：overview
- 更新：{today}
- 来源：本库新建时写入

先读根概念 [{root_concept}](wiki/concepts/{root_concept}.md)。有新资料入库后，把当前判断补到本页。
"""


def concept_md(root_concept: str) -> str:
    today = date.today().isoformat()
    return f"""# {root_concept}

- 类型：concept
- 更新：{today}
- 来源：本库新建时写入，待第一份资料入库后补来源

这是本库的根概念。入库后用原文改写本页，并补上相关链接。
"""


def index_md(title: str, root_concept: str) -> str:
    today = date.today().isoformat()
    return f"""# {title}索引

更新：{today}。先读本页，再进入具体页。原文在 `raw/`。

## 总览

| 页 | 一句话 |
|---|---|
| [wiki/overview.md](wiki/overview.md) | 当前判断和未完成项 |
| [知识网络.html](知识网络.html) | 工作台。由脚本生成，不手改 |
| [TOPIC.md](TOPIC.md) | 标题、分支、边界 |
| [AGENTS.md](AGENTS.md) | 入库、提问、体检 |
| [log.md](log.md) | 做过什么 |

## 概念

| 页 | 一句话 |
|---|---|
| [{root_concept}](wiki/concepts/{root_concept}.md) | 本库根概念，待入库后补全 |
"""


def readme_md(title: str) -> str:
    return f"""# {title}

按 learn-wiki 方法维护。原文放 `raw/`，整理后的知识放 `wiki/`。

## 从哪读

1. 先看 `wiki/overview.md`
2. 看结构打开 `知识网络.html`
3. 查某一概念走 `index.md`
4. 核对原句和数字打开 `raw/`

## 怎么用

- 新资料：放进 `raw/`，然后说「入库」
- 提问：直接问。值得留下的结论，再说「记进知识库」
- 打开学习汇报：说「打开{title}学习汇报」
- 维护约定见 `AGENTS.md`
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="新建 topic 知识库")
    parser.add_argument("--root", required=True, help="要创建的库根目录")
    parser.add_argument("--title", required=True, help="知识库标题")
    parser.add_argument("--root-concept", default="", help="根概念名，默认用标题去掉「知识库」")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    title = args.title.strip()
    root_concept = (args.root_concept or title.replace("知识库", "")).strip() or title

    if root.exists() and any(root.iterdir()):
        marker = root / "TOPIC.md"
        if marker.exists():
            raise SystemExit(f"库已存在，不覆盖：{root}")
        raise SystemExit(f"目录非空且不是知识库，停止：{root}")

    root.mkdir(parents=True, exist_ok=True)
    for name in RAW_DIRS:
        (root / "raw" / name).mkdir(parents=True, exist_ok=True)
        (root / "raw" / name / ".gitkeep").write_text("", encoding="utf-8")
    for name in WIKI_DIRS:
        (root / "wiki" / name).mkdir(parents=True, exist_ok=True)

    write_new(root / "TOPIC.md", topic_md(title, root_concept))
    write_new(root / "AGENTS.md", agents_md(title))
    write_new(root / "README.md", readme_md(title))
    write_new(root / "index.md", index_md(title, root_concept))
    write_new(
        root / "log.md",
        f"# 知识库日志\n\n只追加。按时间往下写。\n\n## [{date.today().isoformat()}] ingest | 建立{title}\n\n- 按 learn-wiki 初始化空库。\n",
    )
    write_new(root / "wiki" / "overview.md", overview_md(title, root_concept))
    write_new(root / "wiki" / "concepts" / f"{root_concept}.md", concept_md(root_concept))
    design = DESIGN_TEMPLATE.read_text(encoding="utf-8") if DESIGN_TEMPLATE.exists() else "# DESIGN.md\n"
    write_new(root / "DESIGN.md", design)
    print(f"created {root}")


if __name__ == "__main__":
    main()
