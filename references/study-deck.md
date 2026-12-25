# 学习汇报交互壳

学习汇报是对内学习界面，不是客户演示稿。

壳文件：`assets/study-deck-shell.html`。生成脚本：`scripts/build_study_deck.py`。改交互只改壳，再重跑生成。

## 交付物

每个 topic 库生成：

- `汇报_学习.html`：翻页学习汇报
- 本地服务：`scripts/serve.py --root <topic-kb>`

默认用本地服务打开。端口从 8769 起，被占用就往后找。

## 交互

- 翻页：目录、底部箭头、左右方向键
- 荧光笔：右上角打开后，选中本页文字即可高亮，按页保存在本机
- 橡皮擦：打开后点高亮，或选中一段文字，即可擦掉对应高亮
- 底部工具条始终是一整条，默认只露出「知识问答 / 改本页 / 钉便利贴」。点其中一个才展开输入区；再点同一项、点空白处或按 Esc 收起
- 知识问答、改本页、钉便利贴的输入行都用「发送」「清空」，样式保持一致
- 知识问答：先查当前库的 wiki 和 raw，整页挑选与问题相关的段落；库里没有直接依据再联网。页面把问题交给当前对话，写成与对话里相同的完整回答。当前对话没有及时写回时，本地服务用同一套先库后联网的检索稿补上。联网只保留能回答问题的公开来源，丢掉跑题结果，并标明尚未写入本库
- 问答弹窗：透明遮罩，本页笔记和便利贴仍可点。标题区分「知识问答」或「知识库 + 联网」。有关闭按钮。选中回答里的文字后，「选定为备注」才可点；确认后钉在本页。关掉弹窗后，可用「查看回答」再打开
- 便利贴：右侧「备注」打开本页便利贴；可手写钉上，也可从问答里选中文字钉上；可拖动、展开、去掉
- 本页笔记：左侧笔记本，按页保存。「本页笔记」和「收起」同一行，「收起」不换行
- 改本页：先点「改本页」展开，再用自然语言改当前页预览。说「恢复本页」还原。不写回 wiki，不改 HTML 源文件
- 继续读：页内 markdown 链接会打开原文预览

## 生成

用户端初始化只跑：

```bash
python3 "$SKILL_ROOT/scripts/open_study.py" --root "<topic-kb>"
```

没有库时加上 `--title`。不要让用户分别跑索引、生成、起服务。需要拆开排查时，才用下面这些脚本：

```bash
python3 "$SKILL_ROOT/scripts/build_qa_index.py" --root "<topic-kb>"
python3 "$SKILL_ROOT/scripts/build_study_deck.py" --root "<topic-kb>"
python3 "$SKILL_ROOT/scripts/serve.py" --root "<topic-kb>" --port 8769
python3 "$SKILL_ROOT/scripts/watch_study.py" --port 8769
```

页面提问后，当前对话读取待办并写回：

```bash
python3 "$SKILL_ROOT/scripts/complete_ask.py" --port 8769 --list
python3 "$SKILL_ROOT/scripts/complete_ask.py" --port 8769 --complete <job-id> --text-file answer.txt --sources-file sources.json
```

先读 `index.md`、相关 wiki 和 raw，整页查找与问题相关的段落。库里没有直接依据再联网。联网结果必须能回答问题本身，丢掉同名歌曲和只撞上泛词的页面，并标明尚未写入本库。不要把回答写进 wiki，除非用户说「记进知识库」。

正文按当前库的概念页和资料摘要生成。概念页顺序跟 `TOPIC.md` 的学习顺序。不承诺一键达到某个已精修 topic 的页数和配图质量。

## 分工

本 skill 只做对内按库学习、可追问出处的学习汇报。对外一页页讲的客户演示不在本 skill 范围内。
