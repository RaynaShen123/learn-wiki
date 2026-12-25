---
name: learn-wiki
description: >-
  Build and maintain a topic knowledge base with raw sources, wiki pages, ingest,
  query, lint, a generated knowledge-graph workbench, and a Q&A index. Use when
  the user asks to 建知识库, 入库, 学习某个 topic, 提问知识库, 体检知识库, 知识网络,
  学习汇报, 打开学习汇报, 初始化学习汇报, 翻页, 便利贴, 改本页, 荧光笔, 橡皮擦, 本页笔记, or to start a new learning wiki for any subject.
  Not for client presentation decks or product prototypes.
license: MIT
compatibility: Requires Python 3, local file read/write, and a coding agent that can run scripts and open local HTML. Network is used only when the knowledge base does not cover a question.
---

# learn-wiki · 学习知识库方法

一套跨 topic、跨编码 agent 的学习库做法。Skill 只提供方法和脚本。每个 topic 自己有一份库，正文不放进本 skill。

给人看的说明在 [README.md](README.md)。本文件给 agent 执行。

对外客户演示不要用本 skill。本 skill 的学习汇报是对内学习界面：翻页、本页笔记、便利贴、荧光笔、橡皮擦、知识问答、改本页。知识网络工作台是另一份 HTML，用户要学习汇报时不要改交工作台。

## 何时启用

用户说出下面任一意图时启用：

- 建一个某某知识库 / 开始学某个 topic
- 把这份资料入库
- 按知识库回答问题 / 记进知识库
- 体检知识库 / 刷新知识网络
- 按当前库整理学习汇报 / 打开学习汇报 / 初始化学习汇报 / 翻页、便利贴、改本页、荧光笔、橡皮擦

若用户要的是客户投屏稿、产品原型或签字交付件，不要硬套本方法。

## 开工前

1. 确认 topic 库根目录。没有库就先跑初始化。
2. 读该库的 `TOPIC.md`、`AGENTS.md`、`index.md`。
3. 脚本一律带 `--root`，指向 topic 库根目录。不要假设当前工作区就是库根。

Skill 根目录记为 `SKILL_ROOT`，即本 `SKILL.md` 所在目录。安装位置见 [references/agent-install.md](references/agent-install.md)。

## 主流程

### 新建库

```bash
python3 "$SKILL_ROOT/scripts/init_topic.py" --root "/path/to/topic-kb" --title "某某"
```

生成 `raw/`、`wiki/`、`TOPIC.md`、`AGENTS.md`、`index.md`、`log.md`、`DESIGN.md`。已存在的库不要覆盖。

### 入库

一次处理一份资料。细节见 [references/ingest.md](references/ingest.md)。

1. 原文放进 `raw/` 对应子目录。不改原文。
2. 写或更新 `wiki/sources/` 摘要页。
3. 回写相关概念页、实体页。新概念值得单独成页时再新建。
4. 更新 `wiki/overview.md`、`index.md`。
5. 重跑工作台和问答索引。
6. 在 `log.md` 追加 ingest 记录。

### 提问

细节见 [references/query.md](references/query.md)。

1. 先读 `index.md`，再读相关 wiki 页。整页查找与问题相关的段落，不要只看开头几段。
2. 精确数字、原句、图表回到 `raw/` 核对。
3. 回答写清依据来自哪一页、哪一份原文。
4. 库里没有直接依据时再联网。联网只保留能回答问题的公开来源，丢掉跑题结果，并标明尚未写入本库。
5. 聊天回答默认不入库。用户说「记进知识库」再写 `wiki/analyses/`。

### 体检

细节见 [references/lint.md](references/lint.md)。先列出发现，未经同意不大改。

### 刷新界面

入库或 wiki 关联变化后必须重跑：

```bash
python3 "$SKILL_ROOT/scripts/update_graph.py" --root "/path/to/topic-kb"
python3 "$SKILL_ROOT/scripts/build_qa_index.py" --root "/path/to/topic-kb"
```

`知识网络.html` 由脚本生成，不手改。

### 学习汇报

用户要学习汇报时，生成并打开 `汇报_学习.html`，不要改交知识网络。细节见 [references/study-deck.md](references/study-deck.md)。

用户端初始化只跑一条命令。用户说「打开某某学习汇报」或「初始化某某学习汇报」即可，不要让用户自己生成索引、起服务、找端口。

```bash
python3 "$SKILL_ROOT/scripts/open_study.py" --root "/path/to/topic-kb"
```

没有库时加上 `--title "某某"`，把「某某」换成用户要学的名字。命令会在需要时建库，生成问答索引和学习汇报，启动本地服务和待办看守，并打开浏览器。成功后打印 JSON，里面有 `url`。

页面上的知识问答和改本页把任务交给当前对话。看守进程打出 `AGENT_LOOP_WAKE_kbask` 或 `AGENT_LOOP_WAKE_pageedit` 时，读 pending，按 [references/query.md](references/query.md) 写回。当前对话没有及时写回时，本地服务用同一套检索稿补上：整页挑选相关段落；库未覆盖时再联网，并丢掉跑题结果。

## 三层

| 层 | 路径 | 谁写 | 规则 |
|---|---|---|---|
| Raw | `raw/` | 人放入 | 只读。可引用，不改原文 |
| Wiki | `wiki/` | 模型 | 摘要、概念、实体、精读、综合 |
| Schema | `AGENTS.md` | 人和模型一起改 | 本库约定。通用写法见 [references/schema.md](references/schema.md) |

人和模型的分工：人选题、放资料、提问、判断哪些结论可用。模型摘要、交叉引用、更新页面、记账、体检。

## 边界

- 不把某个 topic 的 wiki、raw、汇报图打进本 skill。
- 不把某个项目的产品口径、验收范围写进通用流程。那些写在该库自己的 `TOPIC.md` 或 `AGENTS.md`。
- 数字没有原文核对的，标成「声称」或「待核对」。
- 学习汇报交互壳见 [references/study-deck.md](references/study-deck.md)。
- 网页聊天窗口不能跑本地脚本，不承诺同等体验。

## 附加说明

- 页面格式与目录：[references/schema.md](references/schema.md)
- 安装到 Cursor / Claude Code / Codex：[references/agent-install.md](references/agent-install.md)
