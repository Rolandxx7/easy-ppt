# Topic and Materials to Slide Manuscript

Use this procedure when a user asks for a deck from a topic, brief, or related source
materials. The usual starting point is **a topic plus notes/documents, not a finished
page-by-page manuscript**. The skill's job is to help elicit, organize, and write that
manuscript. An existing PPT or user-written slide copy is optional input, not a
prerequisite.

## Keep the interaction simple

Assume the user knows their topic, not AI workflows or slide-writing methods.
Call the deliverable “每页要放的文字” or “逐页内容草稿”. The agent owns outlining,
narrative structure and file formats; do not ask the user to provide `outline.md`,
a prompt, a narrative spine, or a finished manuscript. Accept rough notes and files.
Explain the review fields once if useful: 标题是这一页讲什么，导语是一句话重点，正文是具体内容。

Use existing conversation and materials first. When information is sufficient,
draft immediately. When it is not, normally ask one or two short, easy questions
in the first exchange, focused on what changes the actual content. This is a
restraint guideline, not a reason to skip an indispensable fact. Avoid multi-part
questions that hide a long questionnaire. Recommend routine choices such as page
count and order, briefly stating the assumption alongside the draft; do not make
each choice a separate approval gate. Never assume personal achievements, company
results or numbers.

For example, if all the user says is “帮我做一个面试 PPT”, start with:
“是面试什么岗位？有简历或项目介绍的话直接发来，我来整理每页内容；没有材料也可以简单说说你的经历。”
After reading a resume, ask only for an important missing fact, such as their role
in the strongest relevant project. Do not automatically request company, format,
2–4 projects, every action, every metric, page count and timing all at once.
If the user has nothing written down, invite one relevant experience in their own
words, organize it first, and follow up only where accuracy requires it.

## Confirm the narrative position when missing

Before drafting, establish three essentials: **站在谁的角度叙述、在什么场合、讲给什么人听**.
Read the user's own statements and current-task materials first. If already clear,
use them without asking again. A reference deck's speaker or audience does not
establish the user's situation. Do not silently assume these essentials just to
reduce the question count.

If any essential is absent or ambiguous, ask about only the missing parts in one
short question before drafting the full manuscript. For an otherwise empty brief:
“这份 PPT 是以什么身份、在什么场合，讲给哪些人听？比如，以项目负责人身份，向部门领导汇报项目进展。”
Use an example appropriate to the task, not the same business example every time.
If the role and setting are already known, simply ask “主要讲给谁听？” rather than
repeating the three-part question. Include this in the initial brief intake rather
than adding a later approval round. Read and organize available evidence while
waiting; do not finalize a manuscript in an assumed voice.

Keep the resulting position in `materials.md` or working notes. It determines
pronouns, emphasis, explanation depth and tone throughout the draft. It is not a
fourth manuscript field, separate review checklist, or another confirmation after
the user has answered. If they explicitly delegate the choice, propose a sensible
position, state it briefly with the draft, and continue within that authorization.

## Intake and synthesis

1. **Read before asking.** Establish topic and purpose from existing information.
   Check narrative role, occasion and audience against the rule above; ask about
   missing essentials before drafting. Plan structure yourself rather than sending
   an intake checklist.
2. **Extract source materials.** For `.pptx`, `.docx`, `.pdf`, `.md`, `.txt`, and
   `.html`, use `scripts/extract_materials.py` to save `materials.md`. Use OCR or
   visual transcription for scans when available, and disclose unreadable content.
   Treat old decks as evidence; preserve their page order when requested.
3. **Resolve the minimum essential gaps.** Ask a short question when a fact is
   indispensable. Otherwise write around an unsupported claim, use a supported
   qualitative result, or omit an optional section. Do not invent facts, embed
   pending placeholders in the review draft, or repeatedly ask for every possible
   detail. Background research cannot establish personal or company achievements.
4. **Draft the full page content.** Choose the narrative and propose a suitable
   page count. Save `outline.md` with exactly three fields per page: `标题`, `导语`,
   `正文`. Keep source notes and unresolved research in `materials.md`. Distinguish
   individual contributions from team results; metrics must have evidence.
5. **Present one reviewable draft.** Run `scripts/render_outline_review.py` as
   described in [outline-review.md](outline-review.md). Link it as “查看和修改逐页内容”.
   Say that the user can simply describe changes in chat. Browser editing and file
   return are optional conveniences; explain them only as needed. Do not require
   knowledge of Markdown or AI tools, or separate approval of the chapter skeleton.
6. **Apply feedback and confirm once at the stage boundary.** The user reviews
   title, lead and body together, not each page or field in a separate exchange.
   A response such as “可以，就按这个做” approves the current manuscript. If they
   ask for edits without approving the revised content, make the edits first and
   present the revised draft for one confirmation. If they explicitly approve
   those edits and authorize continuing, apply them and proceed to style without
   another redundant confirmation. Do not ask about metadata or file mechanics.

## Page block

Use the canonical fields in [outline-template.md](outline-template.md):

```markdown
## P<n>
标题：<本页标题>
导语：<one framing sentence>
正文：
<visible copy, values, labels, table rows, or chart annotations>
```

For a title/cover page or a page with no lead by design, use a concise meaningful
lead rather than adding fields or workflow notes. Keep page layout guidance in
`style.md`, not in the manuscript fields.

## Completion check

- Narrative role, occasion and audience are established by the user or explicit
  delegation; the draft uses that position consistently.

- Every source page in scope maps to exactly one outline page unless the user agreed
  to split or merge pages.
- Title, lead, and body are distinct and all visible wording is accounted for.
- Units and qualifications that should appear on the slide remain in `正文`.
- Source tracking and uncertainty remain in working materials, not as manuscript
  review fields.
- The user has reviewed and approved `outline.md` before visual design begins.
