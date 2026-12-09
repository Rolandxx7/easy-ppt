# Style Presets

Eleven complete, converter-safe style specifications. Their values are worked examples, not defaults to paste into a new deck. After choosing a direction, derive the actual type scale, spacing, color roles and composition from current content, viewing context and references using [visual-taste.md](visual-taste.md); validate a real-content sample and then keep tokens stable. Use them when the user names a style preference but no search tool is available, or as a starting point to refine after research. Every value maps directly to a `data-*` attribute.

**Read [visual-taste.md](visual-taste.md) and the [shared aesthetic baseline](aesthetic-baseline.md) first.** Presets are examples, not rules that override the user's choice or approved `style.md`. For management reporting, job competitions, business reviews, and technical/product proposals, use [management-report-style.md](management-report-style.md) as an optional candidate after the user selects or delegates the visual direction — it is a vertical style guide covering color tokens, type scale, semantic infographics, and layout prototypes. Presets 6–11 are solid-fill equivalents for the local HTML converter; another renderer may support additional effects.

**Before using any preset:** follow [style-reference-to-spec.md](style-reference-to-spec.md). After manuscript approval, offer different directions and invite user templates or descriptions if no current-task style has been chosen. Wait for selection or explicit visual delegation; the topic and a generic “continue” do not authorize a default preset.

**When offering directions or responding to a comparison request:** Follow [style-ranking.md](style-ranking.md): the normal flow derives a broader pool and recommends the top three model-assessed concrete styles, with graphics-as-language shared across them. Presets do not occupy permanent A/B/C slots. Use presets as inspiration within the internal candidate pool, with enough visual difference to support a decision. Show concise options and real-copy previews when helpful; write the complete guide only after a direction is chosen or delegated. Do not force three proposals if a preference/reference is already clear. Use this mapping as inspiration:

| Preference | Example starting directions |
|---|---|
| 科技 / tech / 数字化 | 1 Tech Navy · 9 Swiss Modern · 7 Electric Studio |
| 商务 / 汇报 / 企业 | 2 Corporate Gray · 9 Swiss Modern · 5 Premium Black |
| 创意 / 营销 / 年轻 | 4 Creative Orange · 6 Bold Signal · 8 Dark Botanical |
| 学术 / 严谨 / 论文 | 3 Academic Mono · 2 Corporate Gray · 9 Swiss Modern |
| 高端 / 品牌 / 发布会 | 5 Premium Black · 8 Dark Botanical · 11 Vintage Editorial |
| 编辑 / 出版 / 文化 | 11 Vintage Editorial · 10 Notebook Tabs · 3 Academic Mono |
| 活力 / 友好 / 社群 | 4 Creative Orange · 10 Notebook Tabs · 7 Electric Studio |

With a search tool available, research first and adjust the hex values and typography to match current conventions — presets are a fallback, not a substitute for evidence.

---

## 1. Tech Navy 科技深蓝

适合：技术分享、产品发布、AI/数据主题。深封面 + 亮色强调，正文页保持浅底。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #F8FAFC，封面/结尾/金句 #0B1220
- 主色：#38BDF8
- 辅助色：#818CF8
- 正文色：浅底 #334155 / 深底 #E2E8F0
- 次要文字色：#94A3B8
- 字体：Microsoft YaHei
- 页标题 42px，正文 22px
- 页边距：左右 90px，顶部 70px

## 封面页
- 深底 #0B1220；主标题 56px #F8FAFC 居中
- 副标题 24px #94A3B8 居中；下方 160×8px 圆角条 #38BDF8

## 目录页 / 正文列表页
- 浅底 #F8FAFC；标题 #0F172A 42px
- 标题下 60×6px 主色条；要点 22px #334155，行距 1.5
- 要点前用 • 项目符号，无卡片边框

## 表格页
- 表头 #0B1220 白字 20px；斑马纹 #EEF2FF

## 金句页 / 结尾页
- 金句：深底 + 主色圆角块（radius 20）白字居中
- 结尾：深底 + 48px 主文字 + 20px #94A3B8 辅助文字
```

## 2. Corporate Gray 商务浅灰

适合：工作汇报、经营分析、对内对外正式沟通。可作为正式沟通的候选方向，须由用户选择或明确授权采用。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #FFFFFF，封面/结尾 #1E293B
- 主色：#2563EB
- 辅助色：#0EA5E9
- 正文色：浅底 #475569 / 深底 #E2E8F0
- 次要文字色：#94A3B8
- 字体：Microsoft YaHei
- 页标题 40px，正文 22px
- 页边距：左右 90px，顶部 70px

## 封面页
- 深底 #1E293B；主标题 52px #FFFFFF 左对齐 x=120 y=280
- 副标题 22px #CBD5E1；左侧 8×120px 主色竖条

## 目录页 / 正文列表页
- 白底；标题 #0F172A 40px；标题下 60×6px 主色条
- 要点 22px #475569，行距 1.4；一页一论点

## 表格页
- 表头 #334155 白字 20px；斑马纹 #F1F5F9

## 金句页 / 结尾页
- 金句：#F8FAFC 底 + #2563EB 圆角块（radius 12）白字居中
- 结尾：深底 + 46px 主文字 + 20px #CBD5E1 辅助文字
```

## 3. Academic Mono 学术黑白

适合：论文答辩、研究汇报、数据严谨的场景。克制、无圆角、以细线分层。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #FFFFFF，封面/结尾 #111827
- 主色：#111827
- 辅助色：#B91C1C
- 正文色：浅底 #374151 / 深底 #E5E7EB
- 次要文字色：#6B7280
- 字体：标题 SimSun，正文 Microsoft YaHei
- 页标题 38px，正文 20px
- 页边距：左右 90px，顶部 70px

## 封面页
- 深底 #111827；主标题 50px 宋体 #FFFFFF 左对齐
- 副标题 20px #E5E7EB；下方 1px 白色细线分隔

## 目录页 / 正文列表页
- 白底；标题 #111827 38px 宋体
- 标题下 1px #111827 细线（通栏）；要点 20px #374151，行距 1.6
- 圆角一律 0

## 表格页
- 表头 #111827 白字 18px；斑马纹 #F9FAFB；仅保留横向细线

## 金句页 / 结尾页
- 金句：白底 + 上下 1px 细线 + 主色文字居中
- 结尾：深底 + 44px 主文字 + 18px 辅助文字
```

## 4. Creative Orange 活力橙

适合：营销提案、创意脑暴、面向年轻受众的分享。大圆角、暖色、留白充足。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #FFFBF5，封面/结尾 #2B1B12
- 主色：#EA580C
- 辅助色：#FACC15
- 正文色：浅底 #7C2D12 / 深底 #FFEDD5
- 次要文字色：#A8A29E
- 字体：Microsoft YaHei
- 页标题 44px，正文 24px
- 页边距：左右 90px，顶部 70px

## 封面页
- 深底 #2B1B12；主标题 56px #FFF7ED 居中
- 副标题 24px #FDBA74；下方 180×14px 圆角条 #FACC15

## 目录页 / 正文列表页
- 暖白底 #FFFBF5；标题 #431407 44px
- 要点写成卡片：每项一个 #FFFFFF 圆角块（radius 16），22px 文字，块间距 24px

## 表格页
- 表头 #EA580C 白字 20px；斑马纹 #FFEDD5

## 金句页 / 结尾页
- 金句：#EA580C 大圆角块（radius 28）+ #FFFFFF 文字居中
- 结尾：深底 + 48px 主文字 + 20px #FDBA74 辅助文字
```

## 5. Premium Black 高端黑金

适合：品牌发布、战略沟通、高规格对外场合。极简、大留白、金色细线。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #FAF8F3，封面/结尾 #0A0A0A
- 主色：#D4AF37
- 辅助色：#F5E6B8
- 正文色：浅底 #44403C / 深底 #F5F0E6
- 次要文字色：#78716C
- 字体：Microsoft YaHei
- 页标题 40px，正文 20px
- 页边距：左右 100px，顶部 80px

## 封面页
- 深底 #0A0A0A；主标题 52px #F5F0E6 居中，字距宽松
- 副标题 20px #D4AF37；下方 120×2px 金色细线

## 目录页 / 正文列表页
- 米白底 #FAF8F3；标题 #1C1917 40px
- 标题下 2px #D4AF37 细线；要点 20px #44403C，行距 1.8
- 每页只放一个论点，留白不低于 40%

## 表格页
- 表头 #1C1917 金字 18px；斑马纹 #F5F0E6

## 金句页 / 结尾页
- 金句：深底 + 金色文字居中，上下各一条 2px 金线
- 结尾：深底 + 46px #F5F0E6 主文字 + 18px #D4AF37 辅助文字
```

## 6. Bold Signal 大胆信号

适合：观点输出、产品发布、需要冲击力的场合。深底 + 整块橙色焦点 + 大号编号。
降级说明：原风格为深色渐变背景，此处用纯色 #1A1A1A 替代；原导航面包屑改为页码文本。

```markdown
# <主题> — 风格规范

## 全局
- 背景：全篇 #1A1A1A
- 主色：#FF5722
- 辅助色：#2D2D2D
- 正文色：#FFFFFF
- 次要文字色：#A3A3A3
- 字体：Microsoft YaHei
- 页标题 44px，正文 22px
- 页边距：左右 100px，顶部 80px

## 封面页
- 深底 #1A1A1A；左上角 96px #FF5722 章节编号
- 主标题 58px #FFFFFF 左对齐 x=100 y=280
- 副标题 22px #A3A3A3；下方 200×14px 色块 #FF5722

## 目录页 / 正文列表页
- 深底；标题 #FFFFFF 44px 左对齐
- 要点前加大号编号 #FF5722（32px），文字 22px #FFFFFF
- 章节之间用 1px #404040 细线分隔；不使用卡片网格

## 表格页
- 表头 #FF5722 深色字 20px；斑马纹 #2D2D2D

## 金句页 / 结尾页
- 金句：#FF5722 大色块（radius 8）+ #1A1A1A 文字居中
- 结尾：深底 + 48px #FFFFFF 主文字 + 20px #FF5722 辅助文字
```

## 7. Electric Studio 电力工作室

适合：专业提案、技术分享、高对比度现代风格。白蓝上下分屏 + 左侧强调条。
降级说明：原双面板分割与品牌角标用纯色块还原；Manrope 字体改为 Microsoft YaHei。

```markdown
# <主题> — 风格规范

## 全局
- 背景：正文页 #FFFFFF，封面 #FFFFFF + 下半 #4361EE 色块
- 主色：#4361EE
- 辅助色：#0A0A0A
- 正文色：#0A0A0A
- 次要文字色：#4A5568
- 字体：Microsoft YaHei
- 页标题 42px，正文 22px
- 页边距：左右 90px，顶部 70px

## 封面页
- 白底；主标题 56px #0A0A0A 左对齐 x=100 y=240
- 下半幅 #4361EE 色块（y=480 h=240），白色副标题 24px 置于色块内
- 色块左边缘 10px #0A0A0A 竖条

## 目录页 / 正文列表页
- 白底；标题 #0A0A0A 42px 左对齐
- 标题左侧 8×48px #4361EE 竖条；要点 22px #0A0A0A，行距 1.5
- 一页一论点；禁止居中排版

## 表格页
- 表头 #4361EE 白字 20px；斑马纹 #EDF2FF

## 金句页 / 结尾页
- 金句：#4361EE 色块 + #FFFFFF 大字居中
- 结尾：白底上半 + 蓝色块下半，48px 主文字在蓝色块内
```

## 8. Dark Botanical 暗色植物

适合：品牌叙事、文化分享、高质感对外场合。深底 + 暖色点缀 + 衬线标题。
降级说明：原风格的模糊渐变圆与粉金渐变已改为 2px 暖色细竖线 + 小色块点缀。

```markdown
# <主题> — 风格规范

## 全局
- 背景：全篇 #0F0F0F
- 主色：#D4A574
- 辅助色：#E8B4B8
- 正文色：#E8E4DF
- 次要文字色：#9A9590
- 字体：标题 SimSun，正文 Microsoft YaHei
- 页标题 40px，正文 20px
- 页边距：左右 110px，顶部 80px

## 封面页
- 深底；主标题 52px 衬线 #E8E4DF 居中
- 副标题 20px #9A9590；左侧 2×160px #D4A574 竖线
- 右下角 60×4px #E8B4B8 小色块

## 目录页 / 正文列表页
- 深底；标题衬线 #E8E4DF 40px 左对齐
- 标题下 1px #3A3A3A 细线（通栏）；要点 20px #E8E4DF，行距 1.8
- 章节编号用 #D4A574 衬线大字

## 表格页
- 表头 #D4A574 深色字 18px；斑马纹 #1C1C1C

## 金句页 / 结尾页
- 金句：深底 + #D4A574 衬线大字居中，上下各一条 1px 细线
- 结尾：深底 + 46px #E8E4DF 主文字 + 18px #D4A574 辅助文字
```

## 9. Swiss Modern 瑞士现代

适合：数据汇报、咨询提案、严谨清晰的结构化表达。纯黑白 + 红强调 + 非对称网格。
降级说明：原风格可见网格改为细线分隔；Archivo 字体改为 Microsoft YaHei 无衬线。

```markdown
# <主题> — 风格规范

## 全局
- 背景：全篇 #FFFFFF
- 主色：#111111
- 辅助色：#FF3300
- 正文色：#111111
- 次要文字色：#666666
- 字体：Microsoft YaHei
- 页标题 46px，正文 22px
- 页边距：左右 80px，顶部 60px

## 封面页
- 白底；主标题 60px #111111 左对齐 x=80 y=240
- 右上角 120×120px #FF3300 纯色方块
- 副标题 22px #666666；下方 1px #111111 横线

## 目录页 / 正文列表页
- 白底；标题 #111111 46px 左对齐
- 标题下 1px #111111 横线（通栏）；要点 22px #111111，行距 1.5
- 关键数字用 #FF3300；全篇不使用圆角

## 表格页
- 表头 #111111 白字 20px；斑马纹 #F5F5F5；仅保留横向细线

## 金句页 / 结尾页
- 金句：白底 + 左侧 12px #FF3300 粗竖条 + #111111 大字左对齐
- 结尾：白底 + 52px #111111 主文字 + 20px #FF3300 辅助文字
```

## 10. Notebook Tabs 笔记本标签

适合：教育培训、读书分享、编辑感强的轻量内容。奶油纸张块 + 右侧彩色标签。
降级说明：原纸张投影与活页孔装饰已去掉，用纯色纸张块与右侧彩色 tab 色块还原。

```markdown
# <主题> — 风格规范

## 全局
- 背景：全篇 #2D2D2D；内容区奶油纸张块 x=120 y=60 w=1040 h=600
- 主色：#F8F6F1（纸张）
- 辅助色：#98D4BB
- 正文色：纸张上 #1A1A1A
- 次要文字色：#6B6B6B
- 字体：标题 SimSun，正文 Microsoft YaHei
- 页标题 40px，正文 20px
- 页边距：纸张块内左右各 60px，顶部 50px

## 封面页
- 深底 + 居中奶油纸张块；主标题 50px 衬线 #1A1A1A 左对齐
- 副标题 20px #6B6B6B；纸张右侧 4 个 30×90px 色块：#98D4BB / #C7B8EA / #F4B8C5 / #A8D8EA

## 目录页 / 正文列表页
- 深底 + 纸张块；标题衬线 #1A1A1A 40px
- 要点 20px #1A1A1A，行距 1.6；右侧 tab 色块每页保留一组
- 不用圆角，纸张块本身即视觉容器

## 表格页
- 表头 #2D2D2D 白字 18px；斑马纹 #EFEDE6；置于纸张块内

## 金句页 / 结尾页
- 金句：纸张块 + 左侧 8px #98D4BB 竖条 + 深色衬线大字
- 结尾：深底 + 纸张块 + 44px #1A1A1A 主文字 + 18px #6B6B6B 辅助文字
```

## 11. Vintage Editorial 复古编辑

适合：文化、出版、品牌故事、需要文学气质的场合。暖米白 + 深红 + 衬线 + 细横线。
降级说明：原首字下沉效果改为大号衬线文字单独成块；几何装饰简化为一条深红横线。

```markdown
# <主题> — 风格规范

## 全局
- 背景：全篇 #FAF9F7
- 主色：#C41E3A
- 辅助色：#E8D4C0
- 正文色：#1A1A1A
- 次要文字色：#555555
- 字体：标题 SimSun，正文 Microsoft YaHei
- 页标题 42px，正文 20px
- 页边距：左右 100px，顶部 80px

## 封面页
- 暖白底；主标题 54px 衬线 #1A1A1A 居中
- 下方 2px #C41E3A 横线（宽 200px）；副标题 20px #555555
- 左上角章节编号 28px 衬线 #C41E3A

## 目录页 / 正文列表页
- 暖白底；标题衬线 #1A1A1A 42px 左对齐
- 标题下 2px #C41E3A 横线（宽 80px）；要点 20px #1A1A1A，行距 1.7
- 章节编号用衬线大字 #C41E3A

## 表格页
- 表头 #1A1A1A 白字 18px；斑马纹 #F3EFE9；仅横向细线

## 金句页 / 结尾页
- 金句：#E8D4C0 色块 + #C41E3A 衬线大字居中，上下各一条 1px 细线
- 结尾：暖白底 + 46px #1A1A1A 衬线主文字 + 18px #C41E3A 辅助文字
```

---

## Converter Boundaries

These presets stay inside the supported feature set: solid fills, rounded rectangles, text, tables, images. Gradients, shadows, textures, and custom letter-spacing are not representable — approximate them with solid blocks and spacing, and say so in style.md when adapting a reference image.
