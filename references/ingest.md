# Ingest · 入库

一次处理一份资料。先改已有页，再决定要不要新建。

## 步骤

1. 把原文放进 `raw/` 对应子目录。原文已在库中则跳过。不改原文措辞。
2. 读原文。需要时先问人：这篇要强调什么。
3. 在 `wiki/sources/` 写或更新摘要页。页首含类型、更新、来源。写清这是原文、转述还是内部材料。
4. 更新相关 `wiki/concepts/`、`wiki/entities/`。新概念值得单独成页时再新建。
5. 更新 `wiki/overview.md` 里被这篇改动的判断。
6. 更新 `index.md`。
7. 重跑：

```bash
python3 "$SKILL_ROOT/scripts/update_graph.py" --root "<topic-kb>"
python3 "$SKILL_ROOT/scripts/build_qa_index.py" --root "<topic-kb>"
```

8. 在 `log.md` 追加：`## [YYYY-MM-DD] ingest | 标题`

## 摘要页要写什么

- 资料是什么、谁写的、何时
- 它实际说了什么
- 哪些数字已回原文核对，哪些仍是声称或待核对
- 它改动了库里的哪几个判断
- 相关概念和实体的链接

## 不要做的事

- 不把转述写成已经核对的论文事实
- 不在入库时改 `raw/` 原文
- 不把聊天里的发挥写进概念页，除非原文支持
- 不跳过重跑工作台
