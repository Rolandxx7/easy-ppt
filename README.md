# Easy PPT

**把想法整理成内容，把内容设计成演示。**

先打磨逐页内容，再用文字描述选定全局风格，由模型逐页设计并生成可编辑的 PowerPoint。

作者：[dipdip](https://github.com/Rolandxx7) · [English](README.en.md) · [MIT License](LICENSE)

![Easy PPT：先确认内容逻辑，再确认视觉语言，最后生成可编辑的 PPTX](assets/easy-ppt-cover.png)

Easy PPT 是一个帮助你制作演示文稿的 AI Skill。只有一个主题也可以开始；手头有文档、笔记、旧 PPT 或喜欢的模板，也可以一起提供。智能体会帮你梳理内容、设计页面、生成并检查 PPT，你只需在关键阶段提出意见和确认方向。

## 开始使用

在支持 Skills 的智能体中安装：

```bash
npx skills add Rolandxx7/easy-ppt
```

按安装提示选择你使用的智能体，然后直接描述需求：

> 用 easy-ppt 帮我做一份产品经理面试 PPT，我有几份项目资料可以参考。

> 把这些材料整理成给客户讲的产品介绍，控制在 8 页左右。

> 内容已经确定了，请参考这个模板，做成图形表达为主、留白较多的 PPT。

不需要预先写好逐页稿，也不需要编写设计规范或运行生成代码。使用体验取决于所用智能体的文件处理与工具执行能力。

## 三步完成一份 PPT

| 阶段 | 智能体帮你做什么 | 你需要做什么 |
|---|---|---|
| **① 打磨内容** | 了解用途、听众、讲述角度和页数，整合材料，在对话中给出完整逐页内容 | 阅读草稿，提出修改并确认 |
| **② 确认全局风格** | 文稿确认后，以文字推荐整套视觉方向，也可读取你喜欢的风格参考 | 选择或修改推荐方向，或上传喜欢的 PPT、PDF、图片及提供链接，确认全局风格 |
| **③ 设计并交付** | 在已确认的全局风格下，按每页内容自主设计，生成、检查并修正 PPT | 打开成品，继续编辑或提出调整 |

默认标题页计入总页数。每页按内容需要组织：可以是一句主张、一段流程、一组对比，也可以是图表或必要说明。文稿在对话中集中修改和确认，无需逐页填写表单。

通常只需集中确认完整文稿和文字全局风格。默认不生成三套可视化样板，各页构图由模型自主完成；选定后直接制作，不逐页审批或追加启动确认。已有确认和明确授权沿用。只有你明确想看样板时才增加可视化，成品实际渲染检查继续保留。

如果你已有明确的模板、选定的方向，或希望智能体自行决定，也可以直接说明。

## 让信息更容易被看懂

- **从零开始，也能接着做。** 支持从主题起步、整合多份材料、重做旧稿，或修改已有页面。
- **先选整套语言，再设计每页。** 全局风格用文字说清楚；模型据各页任务自主组织画面，最后检查真实成品。
- **让图形承担表达。** 根据内容中的真实关系使用流程、对比、汇聚、反馈、指标和图表，搭配必要的短标签与解释。
- **保留信息的准确性。** 提炼文字时保留事实、数值、单位和限定条件；没有依据的关系与数据不添加。
- **交付后还能改。** 核心文字、图形、表格和图表使用可编辑对象；照片与插画等素材保留为图片。

## 适合哪些场景

产品介绍、工作汇报、项目复盘、面试与述职、技术方案，以及需要把零散资料整理成清晰演示的场景。

你可以上传喜欢的 PPT、PDF、截图或图片，也可以直接说“更简洁”“图形多一点”“适合正式汇报”。智能体会结合内容和工具能力提出方案；特殊效果和复杂版式以最终成品的实际验证为准；可视化样板按需提供。

## 你会拿到什么

- 按演示主题命名的可编辑 `.pptx` 文件。
- 已选全局风格的文字说明与设计来源。
- 具备渲染能力时的实际页面预览，以及检查结果和必要的使用说明。

如果当前环境不能渲染 PPT，仍会说明文件的检查情况和未验证项。最终字体与排版以实际打开环境为准。

<details>
<summary>开发与运行说明</summary>

默认生成需要 Python 3.9+、python-pptx 和 Pillow。材料提取等可选依赖见 [requirements.txt](requirements.txt)；可使用宿主的后台页面导出能力或已授权的隔离环境生成预览。本地渲染需要 LibreOffice、Poppler 和可用字体。

以下供智能体和开发者使用，普通用户无需手动执行：

`--init` 默认只列来源，不预选要点或整页布局；完成设计后才能生成。新页先按[设计流程](references/design-process.md)确定实际证据与表达，再用 [canvas](references/authored-pages.md)构建完整原生画面，或复用区域内组件。正式全稿检查设计是否落实到实际对象；旧 v3 输入继续兼容。

```bash
python scripts/plan_deck.py --init 主题/outline.md --output 主题/style.md
python scripts/plan_deck.py --native-catalog
python scripts/confirm_style.py 主题/style.md --text --name "本次已选方案" --description "实际已选的整套视觉语言" --evidence "实际全局风格选择回复及上下文"
python scripts/build_deck.py 主题/style.md --output 主题/演示标题.pptx
python scripts/check_deck.py 主题/演示标题.pptx --require-full
python scripts/render_pptx_preview.py 主题/演示标题.pptx --contact-sheet
```

制作前核对逐页内容和信息关系；确认文字全局风格后，模型再完成逐页实际设计。可视化样板工具保留为用户按需启用的能力。详细用法见 [Skill 入口](SKILL.md)、[内容输入](references/content-input.md)、[调用示例](references/model-playbook.md) 和 [全局风格记录](references/executable-style.md)。

交互规范：[三阶段交互](references/interaction-flow.md)。

开发状态与验证：[3.10.3 范围与验证](references/optimization-status.md) · [历史同材料完整生成对照](references/design-workflow-benchmark.md)。

质量优化：[构图比较、风险报告与隔离验收](references/quality-review.md)。

视觉纪律：[把载体、锚点与母题从说明变成写文件前的硬约束](references/visual-discipline.md)（`build_deck.py` / `check_deck.py` 默认开启，`--no-strict` 显式关闭；门禁状态写入 contract 与 PPTX，含配图安排、图片来源、说明文字字阶与空轮廓检查）。

区域组合：[接口](references/region-composition.md) · [单一 style.md 示例](examples/nested-regions/style.md)。

示例：[产品介绍](examples/cases/product-intro/content.json) · [经营复盘](examples/cases/operating-review/content.json) · [技术方案](examples/cases/technical-proposal/content.json) · [较高密度内容](examples/cases/dense-manuscript/content.json)。示例数值为演示用途。

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
node tests/test_style_gallery_client.js
python tests/validate_design_pipeline.py --output /tmp/easy-ppt-validation
# Optional: supported OS sandbox + LibreOffice/Poppler
python tests/validate_review_pipeline.py --output /tmp/easy-ppt-review-validation
```

</details>

## 许可

本项目采用 [MIT License](LICENSE)。资源与依赖的许可信息见 [第三方声明](THIRD_PARTY_NOTICES.md)。
