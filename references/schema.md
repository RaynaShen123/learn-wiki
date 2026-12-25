# Schema · 页面格式与目录

每个 topic 库根目录自包含。路径一律相对库根，不要写死某个项目文件夹名。

## 目录

```
<topic-kb>/
  TOPIC.md           标题、根概念、分支、主链、边界
  AGENTS.md          本库 schema
  README.md          给人看的入口
  DESIGN.md          工作台配色
  index.md           内容目录。回答前先读
  log.md             只追加的时间线
  raw/
    articles/        文章原文
    courses/         课程、幻灯、讲义
    papers/          论文 PDF 与检索抽出
    notes/           自己的笔记原文
    internal/        已归档的内部材料，只读
    assets/          图片与附件
  wiki/
    overview.md
    sources/         每份资料一页摘要
    concepts/        概念
    entities/        人、机构、工具、方法名
    methods/         精读笔记
    analyses/        跨资料综合
  知识网络.html      脚本生成，不手改
  汇报_学习.html     学习汇报。翻页、笔记、便利贴、荧光笔、问答、改本页
  qa_index.json
  qa_index.js
  md_pages.js
```

## TOPIC.md

至少写清：

- 标题
- 根概念（工作台中心节点，对应一篇概念页或总览）
- 知识分支：id、标题、一句说明、左右侧
- 可选主链步骤
- 本库边界：哪些结论不能写进别的文档

分支也可以不写。脚本会按 wiki 类型生成默认分支：概念、实体、精读、综合、资料、总览。

## wiki 页开头

```markdown
# 标题

- 类型：concept | entity | source | method | analysis | overview
- 更新：YYYY-MM-DD
- 来源：相对路径，可多条
```

正文要求：

- 先写这件事是什么，再写和当前学习目标的关系。
- 关键说法标注来源。数字没有原文核对的，标成「声称」或「待核对」。
- wiki 结论必须能回到 `raw/`。论文数字以 PDF 或正式全文为准，检索抽出只作查找。
- 可点击链接从库根写起，例如 `wiki/concepts/光合作用.md`。不要只写 `光合作用.md`。
- 页与页之间要有交叉链接，避免只能从索引找到的孤儿页。

## 导航文件

- `index.md`：按总览、概念、实体、资料、精读、综合列出页面和一句话。
- `log.md`：只追加。格式 `## [YYYY-MM-DD] ingest | 标题`，query / lint 同理。
