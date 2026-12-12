> v2 新任务以 [原生运行时](native-runtime.md)、[语义组件](semantic-components.md) 和 SKILL.md 为准。本页保留旧版 HTML/草图的专项参考，不构成新路径的额外文件或确认要求。

# Slide Patterns

Per-slide-type HTML patterns, visual standards, and the html2pptx schema. The converter accepts only the tags and attributes documented here — CSS is ignored.

Visual taste decisions (colors, fonts, layout character) are governed by [visual-taste.md](visual-taste.md), which must be read before writing `style.md`. This file only defines how those decisions are expressed in HTML.

## 1. Global Visual Standards

| Element | Default |
|---|---|
| Canvas | 1280 × 720 px (16:9) |
| Background | `#FFFFFF` content slides; `#0F172A` cover / closing / quote slides (default only) |
| Primary | `#2563EB` |
| Accent | `#38BDF8` |
| Body text | `#334155` on light; `#CBD5E1` on dark |
| Muted text | `#64748B` |
| Font | Microsoft YaHei (one face throughout) |
| Slide title | 40 px bold |
| Body | 20–24 px |
| Margins | 90 px horizontal, 70 px top |

Use exact hex values. These are fallback defaults only; an approved `style.md` may specify a different background or color system.

## 2. HTML Schema (html2pptx.py input)

```html
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>deck</title></head>
<body data-w="1280" data-h="720">

<section class="slide" data-bg="#FFFFFF">
  <!-- flat elements only -->
</section>

</body>
</html>
```

- `data-w / data-h`: canvas size (default 1280×720).
- One `<section class="slide">` = one slide. Elements are stacked in document order (later ones on top).
- `data-bg`: page background.

| Tag | Purpose | Required attrs | Optional attrs |
|---|---|---|---|
| `h1`–`h4` | Title text box | data-x, data-y, data-w | data-h*, color, size, bold, align, valign, font, line-spacing |
| `p` | Text box | data-x, data-y, data-w | data-h*, color, size, bold, align, valign, font, line-spacing, bullet |
| `ul > li` | Bullet list (• prefix added automatically) | data-x, data-y, data-w | data-h*, color, size, align, valign, font, line-spacing, bullet |
| `div` | Filled block / card (may contain text) | data-x, data-y, data-w, data-h | fill, radius, color, size, bold, align, valign, font, line-spacing |
| `img` | Image | data-x, data-y, data-w, data-h, src | — |
| `table > tr > td` | Table | data-x, data-y, data-w, data-h | size, color, font, header, header-fill, header-color, zebra, zebra-fill, col-widths |

\* `data-h` is optional for text elements (auto-estimated), required for div / img / table.

Inline tags allowed inside text: `<b> <strong> <i> <em> <br>`. No nested block tags.

| Attribute | Meaning | Values | Default |
|---|---|---|---|
| data-x / data-y / data-w / data-h | Geometry in canvas px | integer | — |
| data-color | Text color | #RRGGBB | #333333 (white on filled div) |
| data-fill | div fill | #RRGGBB | none |
| data-size | Font size in px → pt | integer | h1=56 h2=40 h3=32 h4=26 p/ul=20 div=18 table=16 |
| data-bold | Bold | true/false | true for h1–h4 |
| data-align | Horizontal align | left/center/right/justify | text left; div/table center |
| data-valign | Vertical align | top/middle/bottom | text top; div/table middle |
| data-font | Font family | e.g. Microsoft YaHei | Microsoft YaHei |
| data-line-spacing | Line spacing multiplier | e.g. 1.4 | unset |
| data-radius | div corner radius (px) | integer | 0 |
| data-bullet | Bullet symbol | disc/none | disc for ul |

Table-only: `data-header` (default true), `data-header-fill` (default `#334155`), `data-header-color` (default `#FFFFFF`), `data-zebra` (default true), `data-zebra-fill` (default `#F1F5F9`), `data-col-widths="20,40,40"` (percentages).

`img src` accepts paths relative to slides.html or http(s) URLs.

**Hard validation errors** (conversion fails): illegal tags, nested blocks, invalid inline tags, missing required geometry, bad color/number formats, uneven table rows, mismatched col-widths, missing images.

**Warnings** (resolve before delivery): estimated text overflow → adjust layout/box sizing; use the confirmed expression strategy for shorter labels and semantic graphics; only information/argument/page-count changes require manuscript approval. Element beyond canvas → adjust coordinates.

## 3. Per-Slide-Type Patterns

### Cover

```html
<section class="slide" data-bg="#0F172A">
  <h1 data-x="140" data-y="280" data-w="1000" data-h="80" data-color="#F8FAFC"
      data-size="56" data-align="center">完整主标题（陈述结论或提问）</h1>
  <p data-x="240" data-y="380" data-w="800" data-h="50" data-color="#94A3B8"
     data-size="24" data-align="center">副标题</p>
  <div data-x="560" data-y="470" data-w="160" data-h="12" data-fill="#38BDF8" data-radius="6"></div>
</section>
```

### Contents

```html
<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="500" data-h="60" data-color="#0F172A" data-size="40">目录</h2>
  <div data-x="90" data-y="150" data-w="60" data-h="6" data-fill="#2563EB"></div>
  <ul data-x="110" data-y="200" data-w="600" data-color="#334155" data-size="24">
    <li>第一章：<文字></li>
    <li>第二章：<文字></li>
    <li>第三章：<文字></li>
  </ul>
</section>
```

### Content (list / bullets)

```html
<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="1100" data-h="60" data-color="#0F172A" data-size="40">
    结论式标题：一句话说清本页要点</h2>
  <ul data-x="110" data-y="180" data-w="1060" data-color="#334155" data-size="24">
    <li>要点一</li>
    <li>要点二</li>
    <li>要点三</li>
  </ul>
</section>
```

### Table

```html
<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="1100" data-h="60" data-color="#0F172A" data-size="40">结论式标题</h2>
  <table data-x="90" data-y="170" data-w="1100" data-h="320" data-size="20"
         data-col-widths="22,39,39">
    <tr><td>维度</td><td>方案 A</td><td>方案 B</td></tr>
    <tr><td>成本</td><td>低</td><td>高</td></tr>
    <tr><td>周期</td><td>2 周</td><td>6 周</td></tr>
  </table>
</section>
```

### Quote / Key Message

```html
<section class="slide" data-bg="#F8FAFC">
  <div data-x="140" data-y="200" data-w="1000" data-h="220" data-fill="#2563EB"
       data-radius="24" data-color="#FFFFFF" data-size="36" data-align="center">
    核心结论，<br>一句话说完
  </div>
  <p data-x="140" data-y="460" data-w="1000" data-h="50" data-color="#64748B"
     data-size="22" data-align="center">辅助说明</p>
</section>
```

### Closing

```html
<section class="slide" data-bg="#0F172A">
  <h2 data-x="140" data-y="300" data-w="1000" data-h="80" data-color="#F8FAFC"
      data-size="48" data-align="center">结论回顾 / 行动号召</h2>
  <p data-x="140" data-y="400" data-w="1000" data-h="40" data-color="#94A3B8"
     data-size="20" data-align="center">Q &amp; A · 联系方式</p>
</section>
```

### Geometry Cheat Sheet

Use a unique ASCII `data-object-id` on graphic elements (e.g. `v-input`, `v-library`); the converter writes it as the actual PPTX shape.name for visual.bindings. Visual/balanced pages require a real per-page visual design, not only a diagram label. See [content-expression.md](content-expression.md).

These are examples for a 1280x720 canvas, not overrides for approved style.md. Determine the body region and recalculate group size/position after text condensation. A body start of y=200 is not a mandate to pin all content to the top; follow [layout-composition.md](layout-composition.md). Text-box valign changes inner text only, not whole-page composition.

- Slide title: x=90, y=70, w=700–1100, size=40
- Title underline bar: div x=90, y=150, w=60, h=6
- Body list: x=110, y=200 onward, w=600–1100, size=24
- Full-bleed block: div x=0, y=0, w=1280, h=720
- Table: x=90, y=170, w=1100, rows × row height ≈ h
- Footer: p x=90, y=660, w=1100, size=14, muted color

## 4. Style Sourcing and style.md Output Template

### Source A — user names a style preference (e.g. tech / academic / minimal Chinese)

**Read [visual-taste.md](visual-taste.md) before writing style.md.** It provides default visual suggestions; explicit user requirements and approved styles take priority.

1. Research the style's typical visual conventions with available search tools: dominant color ranges (hex), typography character, title hierarchy, layout habits, decorative elements, whitespace density. Base the proposal on evidence, not stereotypes.
2. Without a search tool, use relevant presets from [style-presets.md](style-presets.md) as inspiration. Offer only as many directions as useful; there is no required three-option set.
3. When the preference is too broad to specify confidently, present distinct complete proposals. If multiple proposals are shown, make them differ in at least 3 of these 4 dimensions: background, accent temperature, typography, and corner treatment. Otherwise draft one complete style specification directly.
4. Use one or more real-copy page previews when they will help the user judge the direction. Do not require three previews when the preference or supplied reference is already clear. See visual-taste.md §7.
5. Write the agreed direction into `style.md` and ask the user to confirm it before building the full deck. If the user asks to mix directions, re-run the visual-taste.md §8 self-check.

### Source B — user uploads a reference template image

1. Quantify the colors first — do not eyeball hex values:

```bash
python scripts/extract_style.py reference.png
```

   The script reports background / text / primary / accent hex, share, contrast ratio, and a full palette. The accent is chosen by hue distance from the primary color.
2. Inspect the image for what the script cannot measure: font character (serif / sans-serif / monospace, plus a CJK substitute if needed), title-to-body size ratio, alignment, whitespace density, recurring decorative blocks / lines / cards, header and footer habits.
3. Rebuild that style in style.md. Where exact reproduction is impossible, state the closest approximation explicitly.
4. The converter supports only solid fills, rounded rectangles, text, tables, and images. Gradients, shadows, and complex decorations must be approximated within those limits — never promise an effect the converter cannot produce.

### Template

The following is a worked example, not a universal palette, type scale or layout. Derive actual parameters from the current manuscript, viewing context, brand/reference and chosen direction using [visual-taste.md](visual-taste.md) and [style-output-template.md](style-output-template.md). Do not copy these numbers into every style.md.

```markdown
# <PPT 主标题> — 风格规范

## 全局
- 背景：正文页 #FFFFFF，封面/结尾 #0F172A
- 主色：#2563EB
- 辅助色：#38BDF8
- 正文色：浅底 #334155 / 深底 #CBD5E1
- 次要文字色：#64748B
- 字体：Microsoft YaHei
- 页标题 40px，正文 20-24px
- 页边距：左右 90px，顶部 70px

## 封面页
- 深色全幅背景；主标题 56px 白色居中（y≈280）
- 副标题 24px #94A3B8 居中；其下 160×12px 圆角辅助色条

## 正文列表页
- 白底；页标题 40px 深色（#0F172A）；要点 24px，行距 1.4

## 表格页
- 表头 #334155 白字 20px；斑马纹 #F1F5F9

## 金句页 / 结尾页
- 金句：浅灰底 + 主色圆角块 + 白字居中
- 结尾：深色底 + 48px 主文字 + 20px 辅助文字
```

For the local HTML path, every visual value must be directly translatable into a supported `data-*` attribute. Page layout labels belong in `style.md` or the generated page specification, not in the three-field `outline.md`.

## 5. Complete Example

Five-page deck: `python scripts/html2pptx.py slides.html 演示标题.pptx`

```html
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>AI 时代的演示文稿生产</title></head>
<body data-w="1280" data-h="720">

<section class="slide" data-bg="#0F172A">
  <h1 data-x="140" data-y="280" data-w="1000" data-h="80" data-color="#F8FAFC"
      data-size="56" data-align="center">AI 时代的演示文稿生产</h1>
  <p data-x="240" data-y="380" data-w="800" data-h="50" data-color="#94A3B8"
     data-size="24" data-align="center">从零到交付的三阶段工作流</p>
  <div data-x="560" data-y="470" data-w="160" data-h="12" data-fill="#38BDF8" data-radius="6"></div>
</section>

<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="500" data-h="60" data-color="#0F172A" data-size="40">目录</h2>
  <div data-x="90" data-y="150" data-w="60" data-h="6" data-fill="#2563EB"></div>
  <ul data-x="110" data-y="200" data-w="600" data-color="#334155" data-size="24">
    <li>为什么需要结构化的 PPT 生产流程</li>
    <li>三阶段工作流详解</li>
    <li>实战演示与常见问题</li>
  </ul>
</section>

<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="700" data-h="60" data-color="#0F172A" data-size="40">
    两代生产模式对比</h2>
  <table data-x="90" data-y="170" data-w="1100" data-h="320" data-size="20"
         data-col-widths="22,39,39">
    <tr><td>维度</td><td>传统模式</td><td>三阶段工作流</td></tr>
    <tr><td>内容定稿</td><td>边做边改，多次返工</td><td>outline.md 先行，一次确认</td></tr>
    <tr><td>风格控制</td><td>依赖模板，难以复用</td><td>style.md 显式规范</td></tr>
    <tr><td>可编辑性</td><td>手工排版</td><td>原生可编辑元素</td></tr>
  </table>
</section>

<section class="slide" data-bg="#F8FAFC">
  <div data-x="140" data-y="200" data-w="1000" data-h="220" data-fill="#2563EB"
       data-radius="24" data-color="#FFFFFF" data-size="36" data-align="center">
    内容与样式分离，<br>单一事实源，确认后再生成
  </div>
  <p data-x="140" data-y="460" data-w="1000" data-h="50" data-color="#64748B"
     data-size="22" data-align="center">outline.md 是内容事实源 · style.md 是风格事实源</p>
</section>

<section class="slide" data-bg="#0F172A">
  <h2 data-x="140" data-y="300" data-w="1000" data-h="80" data-color="#F8FAFC"
      data-size="48" data-align="center">谢谢观看</h2>
  <p data-x="140" data-y="400" data-w="1000" data-h="40" data-color="#94A3B8"
     data-size="20" data-align="center">Q &amp; A · 欢迎交流</p>
</section>

</body>
</html>
```

## 6. Validation and Visual Preview

Run this before conversion:

```bash
python scripts/validate_deck.py slides.html --outline outline.md --style style.md --plan render-plan.json --preview preview.html --strict
```

It checks element overlap, estimated text overflow, canvas overflow, slide-count mismatch, and ordered text equality against the planned on-screen copy in `render-plan.json`. `--strict` makes any warning fail the pre-conversion gate. It can also write `preview.html`, a layout sketch of the HTML source. The sketch is not the final PowerPoint rendering and cannot prove style fidelity; render and inspect the actual `.pptx` before delivery.

Rules:

- Ordered text equality must have zero differences and strict validation must pass before conversion. Then verify and render the final PPTX as described in `local-generation.md`.
- Fix source information in `outline.md`, expression mapping and on-screen copy in `render-plan.json`, and styling in `style.md`, then regenerate. Authorized condensation needs no new manuscript gate; changes to information, conclusions, argument order or page count return to stage 1. See [content-expression.md](content-expression.md).
- Decks over 12 slides: write HTML in batches of 4–6 slides appended to the same file, validating after each batch, to avoid truncated output or missing slides.
