---
version: alpha
name: 学习知识库工作台
description: 通用学习库工作台。左栏导航，上方图谱，下方详情。
colors:
  primary: "#8F4E62"
  on-primary: "#FFFFFF"
  secondary: "#6F6762"
  tertiary: "#4F6B5E"
  neutral: "#FAF6F5"
  surface: "#FFFCFA"
  surface-deep: "#F4E4E7"
  ink: "#403A38"
  line: "#E8D6DB"
  node-line: "#7A6268"
  connector: "#A85A70"
  analysis: "#9A5670"
  green-soft: "#E8EFE9"
---

# DESIGN.md · 学习知识库工作台

工作台只做一件事：在图上定位知识点，在下方读该页详情。

- 左栏导航，上方图，下方详情。详情区大于图区。
- 颜色只区分概念、资料、实体、精读、综合。
- 不用阴影，不用渐变底。节点圆角 6px。
- 界面用简体中文。详情先给关联，再给正文。
- 数字和原句以 raw 为准。

色值以本文件 front matter 为准。某个 topic 若有自己的品牌色，只改本文件，不改脚本。
