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

```markdown
# <Deck title>

## P1
标题：<本页标题>
导语：<一句话引入或本页核心判断>
正文：
- <完整正文要点>
- <数据、单位、图表标签或其他可见文字>

---

## P2
标题：<本页标题>
导语：<一句话引入或本页核心判断>
正文：
<段落正文，或使用 Markdown 表格>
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
