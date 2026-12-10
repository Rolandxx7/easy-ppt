# Outline Manuscript Template

The latest manuscript approved in chat is the content source of truth. Use this
three-field structure for chat output; do not generate a manuscript review file.
Only when downstream tooling needs a file, serialize that approved text verbatim
as internal `outline.md`. Each slide has exactly
three review fields: **标题、导语、正文**. Users review and request edits in chat before
the visual-design stage. Do not include separate source, pending-question, note, or
approval fields. Keep source tracking in working materials; include source wording in
`正文` only when it is meant to appear on the slide.

## Required format

Keep the field labels and order as shown for reliable internal parsing. Users read and approve this manuscript directly in chat. Choose page count and content forms for the task.

For a new deck, **P1 defaults to the title/cover page** and is part of the same
manuscript review, within the agreed total page count. For example, “5 页” normally
means one title page plus four remaining pages, not five body pages plus a cover.
State “共 5 页（含标题页）” with the draft; do not ask a separate cover-approval question.
Follow an explicit body-only count, no-cover request, single content-slide task or
instruction to preserve an existing page arrangement instead. Never prepend a new
cover after manuscript approval. Contents, section dividers and ending pages remain
optional and also count toward the agreed total when included.

On the title page, `标题` is the presentation topic; `导语` is a suitable subtitle or
core proposition; `正文` contains only relevant, already known presenter, occasion or
date information. Keep the three labels, but leave optional fields empty when
unneeded or unsupported. Do not invent an identity/date, add “待补充/无” as visible
copy, or ask for optional metadata merely to fill the page. The detailed body-page
requirements do not force paragraphs or diagrams onto a cover.

```markdown
# <Deck title>

## P1
标题：<整份演示的主题>
导语：<副标题或核心主张；不需要时留空>
正文：
<按需填写已有的汇报人、场合、日期；不需要时留空>

---

## P2
标题：<本页标题>
导语：<一句话引入或本页核心判断>
正文：
<完整正文要点、段落，或使用 Markdown 表格；保留数值、单位及限定条件>
| 列名 | 列名 |
|---|---|
| 内容 | 内容 |
```

## Writing rules

- Every slide has one `标题：`, one `导语：`, and one `正文：` field in that order.
- Write all information the slide must communicate in these fields, including facts, figures, units, relationships and qualifications. After approval, the selected style may translate this information into shorter labels and semantic diagrams while preserving its meaning; protect explicitly verbatim content.
- The title is the page headline; the lead is one concise framing sentence; the body
  contains the detailed information the slide must communicate. It is not a final on-screen word-count requirement; style selection later determines condensed labels and semantic graphics.
- Keep source citations, provenance, and research notes in working materials. Do not
  ask the user to confirm these separately or put them in the review manuscript.
- Do not invent facts or metrics. If an essential fact is missing, ask a focused
  question before finalizing; otherwise draft around the gap without adding a separate
  `待确认` field.
- Do not add a fourth layout or structure field. The style phase decides visual
  treatment. Do not include speaker notes or a presenter script.
