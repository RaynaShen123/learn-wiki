# 安装到编码 agent

同一份 skill 目录，按各家位置放置或做链接。Skill 正文只依赖读文件、写文件、跑 Python、打开本地 HTML。

把下面的 `SKILL_ROOT` 换成实际路径，即本 skill 的 `SKILL.md` 所在目录。

## Cursor

个人 skill：

```bash
git clone https://github.com/RaynaShen123/learn-wiki.git ~/.cursor/skills/learn-wiki
ls ~/.cursor/skills/learn-wiki/SKILL.md
```

项目内也可放到 `.agents/skills/learn-wiki/` 或 `.cursor/skills/learn-wiki/`。

## Claude Code

```bash
mkdir -p ~/.claude/skills
ln -sfn ~/.cursor/skills/learn-wiki ~/.claude/skills/learn-wiki
```

## Codex

```bash
mkdir -p ~/.agents/skills
ln -sfn ~/.cursor/skills/learn-wiki ~/.agents/skills/learn-wiki
```

项目内也可放到仓库的 `.agents/skills/learn-wiki/`。

## OpenAI API / 自建 agent

把整个 `learn-wiki/` 目录作为 skill bundle 提供给支持 Agent Skills 的运行环境。运行环境必须能读 topic 库、写 wiki、执行 `scripts/` 里的 Python。

## 使用时

无论哪个 agent，先定位 topic 库根目录，再读该库 `AGENTS.md`。用户要打开学习汇报时，只跑：

```bash
python3 "$SKILL_ROOT/scripts/open_study.py" --root "/path/to/topic-kb"
```

没有库时加上 `--title "某某"`，把「某某」换成用户要学的名字。其他脚本示例：

```bash
python3 "$SKILL_ROOT/scripts/init_topic.py" --root "/path/to/topic-kb" --title "某某"
python3 "$SKILL_ROOT/scripts/update_graph.py" --root "/path/to/topic-kb"
python3 "$SKILL_ROOT/scripts/build_qa_index.py" --root "/path/to/topic-kb"
```
