# learn-wiki

跨 topic 的学习知识库 skill。每个学科自己有一份库。Skill 只提供方法和脚本，不附带某个 topic 的正文。

适合能读本地文件、写文件、跑 Python、打开本地 HTML 的编码 agent，例如 Cursor、Claude Code、Codex。普通网页聊天窗口做不到同等体验。

## 你怎么说

对已经装好本 skill 的 agent，直接说：

把下面的「某某」换成你要学的名字，例如免疫学、宏观经济学。

| 你说 | 会发生什么 |
|---|---|
| 开始学某某 | 按这个名字建一份空库 |
| 把这份资料入库 | 原文进 `raw/`，并更新 wiki |
| 某某是什么 | 先查库，整页找相关段落；库里没有再联网，丢掉跑题结果，并标明尚未写入本库 |
| 记进知识库 | 把这次问答写成库里的综合页 |
| 打开某某学习汇报 | 生成并打开翻页汇报 |
| 体检知识库 | 先列出问题，未经同意不大改 |

打开学习汇报只需一句。不用自己生成索引、起服务、找端口。

## 安装

需要 Python 3。脚本只用标准库，不必另装第三方包。

把本仓库整个目录放到对应 agent 的 skill 位置，目录名保持 `learn-wiki`：

| Agent | 个人安装位置 |
|---|---|
| Cursor | `~/.cursor/skills/learn-wiki` |
| Claude Code | `~/.claude/skills/learn-wiki` |
| Codex | `~/.agents/skills/learn-wiki` |

也可以放到项目里的 `.cursor/skills/learn-wiki/` 或 `.agents/skills/learn-wiki/`。

```bash
git clone https://github.com/RaynaShen123/learn-wiki.git ~/.cursor/skills/learn-wiki
```

装好后，新开一轮对话，说「开始学某某」即可。把「某某」换成你要建的知识库名字。

## 库里有什么

每个 topic 库自包含：

- `raw/`：原文，只读
- `wiki/`：整理后的概念、摘要、综合
- `index.md`：目录。回答前先读
- `汇报_学习.html`：学习汇报
- `知识网络.html`：结构图。学习时不是必开

## 学习汇报

说「打开某某学习汇报」后，agent 会生成页面、启动本地服务，并打开浏览器。

汇报里可以翻页、写本页笔记、钉便利贴、用荧光笔和橡皮擦、做知识问答、改本页。

知识问答先查当前库，并在整页里找与问题相关的段落。库里没有直接依据再联网，丢掉跑题结果，联网内容会标明尚未写入本库。选中回答里的文字，可以钉成便利贴。

改本页只改当前预览，不写回 wiki，也不改 HTML 源文件。说「恢复本页」可以还原。

## 目录

```
learn-wiki/
  SKILL.md                 agent 开工先读
  README.md                本文件，给人看
  LICENSE
  assets/                  工作台和学习汇报的 HTML 壳
  scripts/                 建库、入库后刷新、打开学习汇报
  references/              页面格式、入库、提问、体检、安装
```

Agent 执行细节以 [SKILL.md](SKILL.md) 为准。安装到其他 agent 见 [references/agent-install.md](references/agent-install.md)。

## 许可

MIT。见 [LICENSE](LICENSE)。
