---
name: easy-ppt
description: "引导用户从零制作或基于已有材料重制可编辑演示文稿：先整理并确认逐页文稿，再将风格样例转成 style.md，最后生成和检查可编辑 PPT。适用于内容或表达仍需共同打磨的任务；不用于只读分析或改法已明确的局部修改。"
license: MIT
allowed-tools:
  - Bash(python*scripts/extract_materials.py*)
  - Bash(python*scripts/extract_style.py*)
  - Bash(python*scripts/render_outline_review.py*)
  - Bash(python*scripts/html2pptx.py*)
  - Bash(python*scripts/validate_deck.py*)
  - Bash(python*scripts/verify_handoff.py*)
  - Bash(python*scripts/render_pptx_preview.py*)
metadata:
  version: "1.5.0"
  compatibility: "宿主中立的三阶段文本工作流，不依赖其他 Skill 或指定模型。原生幻灯片组件可调用时优先直接生成；否则由 Skill 使用本地 PPTX 工具生成。材料提取与本地渲染需 Python 3.9+ 及 python-pptx / beautifulsoup4 / lxml / pillow；最终 PPTX 图片预览另需 LibreOffice 和 Poppler；材料提取另需 python-docx / pypdf。"
---

# Easy PPT

带用户依次完成三件事：**逐页文稿 → `style.md` → 可编辑 PPT**。每一阶段先交付可审阅的成果，再进入下一阶段；不要让渲染器替用户决定内容，也不要在内容和风格未定时直接生成整套幻灯片。
需要详细方法时再读 `references/`；相对链接从本文件所在目录算起。

## 核心原则

- **内容与视觉分离**：`outline.md` 写每页要展示的**文字内容**（说什么），`style.md` 定义**视觉风格**——文字与图形如何搭配、各占多少：文字为主少图形，或图形为主少文字，取决于所选风格（怎么呈现）。文字不必全部转成图形。两份各自是唯一事实源：改内容先改 outline，改视觉先改 style，再全量重新生成。
- **面向普通用户、克制提问**：用“每页要放的文字”“PPT 的样子”等通俗表达，不要求用户懂 AI、提示词或规范文件。先读已有信息，合并询问缺项；必须先核对页数、叙述角度、听众和基础内容。页数不确定时给建议供确认，用户明确授权自行决定时直接采用并说明；结构由智能体安排。完整文稿集中审阅一次，用户已明确同意后不重复确认。
- **文稿起草前检查**：确认总页数、以谁的角度讲、讲给谁听、是否有可用基础内容；已知的不重复问，缺项合并简短询问，不发四轮问卷。没有现成材料时引导用户简述内容并帮助整理，不能编造事实。
- **先明确叙述立场**：起草前明确“站在谁的角度叙述、在什么场合、讲给什么人听”。用户已说明的不重复问；缺失时合并成一个简短问题，仅问缺项，不根据参考稿身份擅自推断。回答记在工作材料中，不增加文稿字段或额外确认关卡。
- **先写完整文稿**：可先草拟提纲帮助组织长 deck，但不把骨架确认变成所有任务的额外关卡；用户要先看逐页内容，并在进入视觉阶段前确认 `outline.md`。
- **文稿不是演讲稿**：outline.md 写的是页面文字内容，不写口播稿或讲者备注。
- **风格显式化**：根据用户偏好、模板或调研证据写出 `style.md`，并在生成 PPT 前让用户确认。偏好不明确时再给不同方向供选择；不默认强迫用户比较三套方案。
- **可编辑交付**：PPT 中的标题、正文、表格、图表和示意图优先用原生对象搭建。整页截图不能算可编辑 PPT；素材照片、品牌图等必要图片可以作为图片对象保留。

## 工作目录

所有产物放在一个 `<主题>/` 目录里。约定见 [工作目录](references/workdir.md)。

## 选择范围

| 当前任务 | 怎么走 |
|---|---|
| 用户要从零制作，或基于旧 PPT/稿件重做内容与表达 | 走下方三阶段流程；旧 PPT 和用户给的文稿/风格样例均作为输入 |
| 改法已明确的局部任务（如只替换一段文案或改一个颜色） | 直接改源文件并重新生成，不重复跑三阶段 |
| 只想读懂一份已有 PPT | 不在本 Skill 范围内，直接读文件回答 |
| 已有 outline.md + style.md，选择渲染方式 | 跳到「交付路径」 |
| 用户明确要求风格调研、看图选风格，或要写 style.md | 读 [审美规范](references/visual-taste.md)，按任务需要选择调研、参考模板或预设路径 |
| 管理汇报 / 竞聘 / 经营分析 / 技术方案等场景 | 读 [管理汇报视觉规范](references/management-report-style.md) 作为 style.md 底座 |
| 需要风格灵感且无法调研 | 读 [风格预设](references/style-presets.md)，按偏好选一个方向；仅在需要比较时提供多方案 |

## 三阶段流程

| 阶段 | 做什么 | 闸门 |
|---|---|---|
| **1 逐页文稿** | 从主题和相关材料起步，起草前先核对总页数、叙述角度/场合、听众、基础内容，合并询问缺项；页数未定时先建议并取得同意，或遵循用户明确授权；由 Skill 起草每页仅含“标题、导语、正文”的 `outline.md`。随后运行 `render_outline_review.py` 生成可点击打开、可直接编辑并能下载修改稿的审阅页；以“查看和修改逐页内容”提供链接，用户可直接在对话中说修改意见；网页编辑和下载回传仅是可选方式，不要求懂 Markdown。集中确认完整内容，不逐页逐字段反复确认。 | **用户确认文稿后进入下一阶段** |
| **2 风格规范** | 文稿确认后，用通俗语言引导用户确定“PPT 的样子”：结合用途推荐整体感觉、文字/图形主次与信息密度，帮助选择文字为主、图文均衡或图形为主，并邀请上传喜欢的 PPT、PDF、截图或链接，或用文字描述。由智能体整理 `style.md`，不要求用户理解、编写或上传该文件。若没有，结合主题给出可视化参考方向，并在展示方向的同一条消息或选择界面中，主动说明也可上传喜欢的 PPT/PDF/图片模板、发送链接，或用文字描述偏好，不必局限于列出的方案；若用户觉得不合适，继续接收文字描述或新的图片/PPT/PDF样例，按 [风格提取规程](references/style-reference-to-spec.md) 迭代；按 [组件保存与复用规程](references/component-library.md) 保存所需组件定义、参考素材与代表页样板，在 `style.md` 中引用；向用户展示有感知的视觉方案与实际内容样板，帮助选择图形表达方式、留白和信息密度；明确采用的方向后写成 `style.md` 的强约束，模型负责实现。样板可由用户明确免除，不强制三选一或额外确认。 | **用户确认 `style.md` 后开始生成** |
| **3 可编辑 PPT** | 用户确认两份规范后，读取[渲染职责契约](references/rendering-contract.md)。模型负责理解文稿、把 `style.md` 编译成逐页构图；有原生组件则 Skill 直接调用，没有则模型写本地页面规格、Skill 代码负责确定性渲染和机械校验。将已确认的视觉选择映射到逐页构图与检查标准；对最终 PPTX 进行视觉回环，偏离方案先修正，不能擅自换风格后交付。 | **PPT 已生成，内容、风格和可编辑性检查通过** |

## 交付路径

| 情况 | 路径 |
|---|---|
| 当前宿主提供可调用的原生幻灯片组件 | **原生生成**：读取 [原生生成规程](references/handoff.md)，将两份已确认规范交给组件并直接调用生成；将生成的 PPT 保存或导出到工作目录，再检查对象、文案和版式。不要停在提示词或交接说明 |
| 当前宿主没有可调用的原生幻灯片组件 | **Skill 本地生成**：按 [本地生成规程](references/local-generation.md) 编写 `slides.html` → 运行 `validate_deck.py` 检查并生成预览 → 运行 `html2pptx.py` 产出 `.pptx`。对于转换器不支持但可编辑实现的版式，使用 `python-pptx` 构建对象并保存 `.pptx`；不得要求用户代跑脚本或改做手工 |

路径由 Skill 根据当前可用能力自动决定，不要求用户判断工具或手动选择。无论使用哪种工具，都要将 PPT 保存到主题工作目录，按用户指定名称或简洁的演示标题命名最终文件（如 `产品方案汇报.pptx`），提供可打开的文件链接，并检查其保留了可编辑的文本和图形对象；不能仅因“原生”标签假定其结果可编辑。若当前环境没有可用的 PPTX 写入能力，明确说明具体缺失的能力，不要把制作工作转交给用户。

### 本地路径要点

```bash
python scripts/html2pptx.py slides.html 演示标题.pptx
python scripts/validate_deck.py slides.html --outline outline.md --preview preview.html --strict
python scripts/verify_handoff.py 演示标题.pptx --outline outline.md
python scripts/render_pptx_preview.py 演示标题.pptx --output-dir pptx-preview
```

超过 12 页时分批写（每批 4–6 页）追加到同一文件，避免输出截断。schema 与页型模式见
[版式模式](references/slide-patterns.md)。

### 原生生成后的校验

```bash
python scripts/verify_handoff.py 演示标题.pptx --outline outline.md
```

`verify_handoff.py` 比对最终 PPTX 的逐页有序文本流，覆盖率只代表短语覆盖，不能代替差异检查。遇到无法从 PPTX 文本层读取的图表标签会明确标成未验证；还需看最终渲染图。

## 按需再读

| 出现了什么 | 读 |
|---|---|
| 已完成逐页稿，需要交给用户逐页确认和修改 | [文稿审阅页](references/outline-review.md) |
| 用户提供逐页文稿、旧 PPT 或需要从材料整理每页文稿 | [文稿提取规程](references/source-to-outline.md) |
| 用户提供参考 PPT、PDF、截图、图片或旧 `style.md` | [风格提取规程](references/style-reference-to-spec.md) |
| **写 style.md 之前（强制）、模型审美不一、用户要求比较风格** | [审美规范](references/visual-taste.md) |
| 管理汇报、竞聘述职、经营分析、技术/产品方案 | [管理汇报视觉规范](references/management-report-style.md) |
| 叙事定位拿不准，或要对内/对外基调、想听/需要听 | [内容工作流](references/content-workflow.md) |
| 要写逐页完整文稿、不确定模板格式 | [逐页文稿模板](references/outline-template.md) |
| 要定配色字号、选页型、写 HTML、看完整示例 | [版式模式](references/slide-patterns.md) |
| 用户说风格偏好但无法联网调研 | [风格预设](references/style-presets.md) |
| 编写完整 `style.md`，需要结构、粒度和验收标准 | [风格规范输出模板](references/style-output-template.md) |
| 需要保存模板组件、代表页样板并在生成中复用 | [组件保存与复用规程](references/component-library.md) |
| 开始按确认的文稿和风格生成 PPT | [渲染职责契约](references/rendering-contract.md) |
| 调用原生 presentation 组件生成 PPT | [原生生成规程](references/handoff.md) |
| 宿主没有原生生成组件，需要由 Skill 本地生成 PPT | [本地生成规程](references/local-generation.md) |
| 不确定产物放哪、改完该重生成哪些文件 | [工作目录](references/workdir.md) |

## QA checklist

```
□ 叙事定位已写入 outline.md 头部或工作材料，全文基调一致（对内协同 / 对外价值）
□ `outline.md` 每页仅含标题、导语、正文；审阅页可打开、编辑并导出修改稿，用户已确认文稿
□ 长 deck 的标题串读后能表达完整论证；必要事实缺口已在文稿确认前向用户澄清，审阅文稿没有待确认占位符
□ 用户已确认易懂的视觉方案，智能体已记录到 `style.md`，包含图文主次、信息密度、页型例外和可执行设计规则；模板特征或研究结论可追溯，颜色、字体、版式语言明确
□ Skill 已按宿主能力自动选择原生组件或本地生成，并实际生成 PPT 文件
□ 文字、表格、图表和示意图保持为可编辑对象；没有把整页当作图片交付
□ 文案、页数、事实依据、版面适配和关键视觉均已检查；依据记录在工作材料，不增加文稿审阅字段
□ 本地路径：validate_deck.py --strict 无错误/警告；回读最终 PPTX 并渲染实际 PNG
□ 原生生成路径：verify_handoff.py 无文案差异；渲染最终 PPTX 并检查视觉与编辑对象；图表等未提取文字已人工核对并确认
□ 修改已确认的标题、导语、正文或页数时，先回到阶段一重新确认，再更新视觉映射并生成
```

## 能力边界

- 转换器只支持纯色块、圆角矩形、文本、表格、图片；渐变、阴影、纹理需降级为近似。
- `preview.html` 是布局草图而非最终 PPTX 的真实排版；最终视觉回环必须检查 `render_pptx_preview.py` 生成的实际页面。
- `verify_handoff.py` 对普通文本、表格和组对象做有序文案比对；原生图表中的绘制标签可能需要人工视觉检查，脚本会报告未验证项。
- 完整视觉 QA 依赖宿主可读取实际 PPTX 渲染图；缺少渲染能力时不得标记为“完整视觉验收通过”。
- 扫描版 PDF 无文本层时需用户 OCR 或口述要点。
- 看不了图时如实说明「未验证实际视觉」。
- 转换器生成的图形可编辑范围受支持对象限制；用图片承载的照片或复杂视觉素材本身不等于可编辑图形。

## Dependencies

```bash
pip install python-pptx beautifulsoup4 lxml pillow
pip install python-docx pypdf
```

Python 3.9+。脚本都在 `scripts/` 下，从工作目录调用时要带完整路径。
最终 PPTX 页面预览另需安装 LibreOffice（`soffice`）和 Poppler（`pdftoppm`）；若宿主已能把 PPTX 渲染为逐页图片，可使用该渲染能力替代。
