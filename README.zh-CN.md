# Easy PPT

[English](README.md)

一个引导用户从零制作或基于已有材料重制可编辑演示文稿的 Skill，依次完成逐页文稿、`style.md` 和可编辑 PPT。支持证据溯源、按需风格提取和渲染后验收。

逐页详细文稿确认信息与逻辑，不要求全文上屏。风格阶段通过同页样板让用户选择文字提炼与图形表达程度；没有明确偏好时，默认提供并通常推荐**图形即表达 / 清爽语义信息图**。模型建立 `render-plan.json` 信息到可编辑对象的映射，代码按计划检查最终上屏文案，模型再结合实际 PPTX 渲染逐页复核信息与风格。映射覆盖不等于自动语义验收。见 [内容转译与映射](references/content-expression.md)。

## 为什么有这个 Skill

直接让模型「做个 PPT」，内容、风格和交付经常同时漂移。这个 Skill 把工作拆成三个可审阅阶段：先确定逐页说什么，再确定如何呈现，最后按已确认的规范生成可编辑文件。

这个 Skill 把上游流程显式化，产出两份资产：`outline.md`（内容）和 `style.md`（视觉语言）。生成工具按已确认的规格执行，并保留可编辑对象。

## 它能做什么

- 动笔前确定**谁讲、讲给谁、什么场合**——对内用协同语气，对外用价值语气
- 长文稿可先拟章节骨架辅助组织，再一次形成可审阅的逐页完整文稿
- 从主题或相关材料起步；缺少关键信息时引导用户补充，再梳理成每页仅含标题、导语、正文的完整文稿 `outline.md`
- 逐页文稿直接以文字在对话中展示、修改并确认，不生成文稿文件或网页审阅页；后续工具需要时才保存已确认文本的内部快照
- 提供**审美判断规范**：反 AI 味检查与可落地的视觉规则；在风格不明确或用户要求比较时提供真实页面预览，不强制每次做三选一
- 内置**管理汇报视觉规范**：色板、字号层级、语义信息图选型库、版式原型与 STAR 叙事，适用于经营分析、述职竞聘、技术方案等场景
- 用通俗语言引导图文主次、信息密度与整体感觉，结合用户喜欢的 PPT、PDF、图片、文字描述或公开参考页，由智能体整理成可执行 `style.md`；颜色可由脚本测量，字体/版式等由视觉检查记录，并标明来源及推断
- **可编辑交付**：使用适配任务的幻灯片工具，保留文本、图表、表格和示意图为可编辑对象；本地脚本可作为受限需求下的备用路径
- **交付验收**：比对最终 PPTX 的逐页文案，渲染实际 PPTX 页面供视觉检查；本地转换前使用严格布局校验，HTML 预览仅为布局草图
- 内容与样式各自是唯一事实源，换渲染器也不漂移

## 快速开始

```bash
# 推荐：由 Skills CLI 按目标 agent 选择其支持的安装目录
npx skills add Rolandxx7/easy-ppt
```

手动安装到项目并供多个 agent 共用时，可将 skill 文件夹放在
`.agents/skills/easy-ppt/`，确保入口文件位于
`.agents/skills/easy-ppt/SKILL.md`。Skills CLI 也可安装到选定 agent
自己的目录；需要指定 agent 或安装到用户级目录时，使用它的 `--agent` 和
`--global` 选项。

然后直接说：

- *"帮我做一份给客户看的产品介绍 PPT"*
- *"从零生成一份 15 分钟的内部分享演示文稿"*
- *"create a presentation for my project from scratch"*

流程是：主题/材料与目标 →（必要时引导补充原始信息）→ 以对话文字起草每页仅含标题、导语、正文的详细文稿 → 用户在对话中修改并确认 → 先提供不同视觉方向并邀请模板/文字参考，待用户选择或明确授权后细化视觉方案并确认，再定稿 `style.md` → 生成并检查可编辑 PPT。用户不需要预先写好逐页文稿或了解 AI；智能体先利用已有信息，核对页数、叙述角度、听众和基础内容，只简短询问缺项，再给出完整草稿集中审阅，修改意见直接在对话中说即可。

## 工作流

| 步骤 | 产出 | 闸门 |
|---|---|---|
| 1 逐页文稿 | 在对话中展示每页标题、导语、正文，不生成审阅文件 | 用户确认对话中的完整文稿 |
| 2 风格规范 | 引导图文主次、信息密度与整体感觉；接收文字或模板参考，由智能体整理 `style.md` | 用户确认易懂的视觉方案与必要样板 |
| 3 可编辑 PPT | 有原生组件则直接调用；没有则由 Skill 本地生成 | 交付前 QA |

需要生图探索风格时优先使用宿主图片能力；没有则自动用宿主幻灯片或本地代码制作单页候选，不要求用户配置生图服务。草图仅用于确认方向，最终仍生成并检查可编辑 PPT。

## 视觉方向参考资源

内置 34 个开源设计配方和 12 张原作者风格示例图，带中文索引与离线候选对比页工具。支持将同一页已确认正文做成三方向，代码固定打包为完整总览图、独立原图及 A/B/C 选项记录，等比例缩放、留白补齐、不裁切；增强预览页在窄屏上下排列，可放大查看。模型引导用户在对话中选择并识别字母、名称、混合方向与修改要求，普通网页不提供假提交按钮；不生成三套全稿。每次只呈现适合当前内容的少量方向；用户仍可上传模板或描述偏好。示例图不代表用户事实，选定后需用实际正文制作样板。资源来源及 MIT 许可见 [第三方声明](THIRD_PARTY_NOTICES.md)。

## 目录结构

```
easy-ppt/
├── SKILL.md                 # 薄入口：路由、闸门、QA、能力边界
├── README.md / README.zh-CN.md
├── LICENSE                  # MIT
├── references/              # 按需读取
│   ├── visual-taste.md      # 审美检查与按需预览规则
│   ├── management-report-style.md  # 管理汇报垂直规范：色板、字号、语义信息图、版式原型
│   ├── content-workflow.md  # 叙事定位、论证结构、行动标题
│   ├── source-to-outline.md # 从主题与材料整理标题、导语、正文并在对话中展示
│   ├── outline-review.md    # 对话文稿审阅约定
│   ├── local-generation.md  # Skill 自行本地生成 PPT 的流程
│   ├── rendering-contract.md # 模型判断与代码渲染的职责边界
│   ├── outline-template.md  # 逐页文稿模板与写作规则
│   ├── style-reference-to-spec.md # 将参考 PPT/PDF/图片归纳为 style.md 的流程
│   ├── slide-patterns.md    # HTML schema、逐页版式、style.md 格式
│   ├── style-presets.md     # 十一套完整风格预设
│   ├── handoff.md           # 由 Skill 直接调用原生幻灯片组件的规程
│   └── workdir.md           # 产物目录约定
├── scripts/
│   ├── extract_materials.py # docx / pptx / pdf / txt / md / html 文本提取
│   ├── extract_style.py     # 从模板图量化主色 hex
│   ├── html2pptx.py         # 受约束 HTML → 可编辑 .pptx
│   ├── validate_deck.py     # 重叠 / 溢出 / 覆盖校验 + 浏览器预览
│   ├── render_plan.py       # 信息到对象映射、数值与复核记录校验
│   ├── verify_handoff.py    # 回读最终 PPTX 并和 render-plan.json 比对上屏文案
│   ├── render_pptx_preview.py # 将最终 PPTX 逐页渲染成图片供视觉验收
│   └── render_outline_review.py # 旧版可选审阅工具，默认不调用
└── tests/                   # 脚本自动化测试
    └── test_*.py
```

一份 PPT 的所有产物放在同一个 `<主题>/` 目录，约定见 `references/workdir.md`。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 依赖

```bash
pip install python-pptx beautifulsoup4 lxml pillow
pip install python-docx pypdf
```

Python 3.9+。原生组件路径可不依赖本地渲染脚本；本地路径使用仓库脚本。最终 PPTX 图片预览另需 LibreOffice 和 Poppler，或使用宿主内置的 PPTX 逐页渲染能力。

## 背景

方法论来自金字塔原理（结论先行、框架先于细节）、分析式演示中的行动标题与 ghost deck test，以及内容与样式分离为独立事实源。审美规范与风格预设均按本项目转换器能力实现为纯色、可直接落地的规格。

## License

MIT。
