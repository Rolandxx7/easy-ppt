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

Use existing conversation and materials first. Keep questions short and grouped in
one brief intake message; do not send a long questionnaire. The four checks below
are essential, so restraint means asking only about missing items, not skipping
them. Once established, do not ask the user to approve the same information again.
The agent chooses the narrative structure; never assume personal achievements,
company results or numbers.

## Four checks before writing the full manuscript

Read the user's own statements and current-task materials, then establish:

| Check | What must be clear | If missing |
|---|---|---|
| 页数 | Total slide count; a new deck defaults to P1 as its title page within that total. Explicit body-only counts or page arrangements take priority. | Ask whether there is a required count. If unsure, recommend a count including the title page and any optional ending, and ask for agreement in the same intake discussion. No need to make the user design a chapter plan or approve a cover separately. |
| 叙述角度 | Whose perspective the deck represents: an individual role, team, organization, etc.; use the occasion to resolve meaning. | Ask which role/perspective to speak from, and the occasion if unclear. A reference deck's speaker is not the user's role. |
| 听众 | Who will receive the presentation and their relationship to the speaker. | Ask who it is for; do not infer the user's audience from a style reference. |
| 基础内容 | Whether relevant materials already exist, and what can actually be used. | Invite rough notes, documents, an old PPT or a short description. “没有现成材料” is a valid answer, not a blocker by itself. |

These are prerequisites to the complete page-by-page draft, not four separate
approval rounds. Do not silently default page count and present it as agreed.
User-specified values or an explicit delegation such as “页数你定” satisfy the
corresponding check; choose sensibly and state the choice briefly with the draft.
While waiting for missing essentials, read and organize available materials without
finalizing the manuscript in an assumed voice.

For an otherwise empty request such as “我要做一个 PPT”, ask naturally:
“这份 PPT 准备做多少页？想以什么身份、在什么场合讲给谁听？有现成文字、资料或旧 PPT 可以发我吗？没有也没关系，简单说说要讲的内容，我来整理。”
This is an example covering all missing essentials; do not recite it when some are
already known. For “我以项目负责人身份向部门领导汇报，资料在附件”, ask only the
missing page-count preference, read the attachment, and recommend a count if needed.
If the user says “没要求”, propose one concrete count for agreement; if they
explicitly ask you to choose, use that authorization without another confirmation.

Record the settled page count, perspective, audience, occasion and material status
in `materials.md` or working notes. Keep them out of the three manuscript review
fields. Use the narrative position consistently for pronouns, emphasis, explanation
depth and tone.

If no source content exists, help the user build it: ask only for the few facts
needed for the topic, accept an informal answer and organize it. For an interview,
this may be the target role and one relevant experience. General background may be
researched where appropriate; personal or company achievements must come from real
evidence. Do not ask for every project, action and metric at the outset, and do not
invent a biography or results to fill the agreed page count.

## Intake and synthesis

1. **Read before asking.** Establish topic and purpose from existing information.
   Complete the four checks above: page count, perspective/occasion, audience,
   and available content. Ask only about missing items; plan structure yourself.
2. **Extract source materials.** For `.pptx`, `.docx`, `.pdf`, `.md`, `.txt`, and
   `.html`, use `scripts/extract_materials.py` to save `materials.md`. Use OCR or
   visual transcription for scans when available, and disclose unreadable content.
   Treat old decks as evidence; preserve their page order when requested.
3. **Resolve the minimum essential gaps.** Ask a short question when a fact is
   indispensable. Otherwise write around an unsupported claim, use a supported
   qualitative result, or omit an optional section. Do not invent facts, embed
   pending placeholders in the review draft, or repeatedly ask for every possible
   detail. Background research cannot establish personal or company achievements.
4. **Draft the full page content.** After the four checks are settled, choose the
   narrative and write within the agreed or explicitly delegated page count. Present
   the draft directly in chat in a form suited to each page: a claim, process, comparison, evidence, or explanation. Titles and leads are optional; do not force three fields. Keep source notes and unresolved research in `materials.md`. Distinguish
   individual contributions from team results; metrics must have evidence.
5. **Present the manuscript as chat text.** Follow [outline-review.md](outline-review.md).
   Show the actual content and relationships for every page in order. Do not generate a
   manuscript file or HTML review page, offer a download link instead of the text,
   or ask the user to return a file. For a long deck, send ordered text batches
   without requiring separate approval for every batch; make the full draft
   available before asking for overall confirmation.
6. **Apply feedback and confirm once at the stage boundary.** The user reviews
   the complete manuscript together, without a separate exchange for every page or field.
   A response such as “可以，就按这个做” approves the current manuscript. If they
   ask for edits without approving the revised content, make the edits first and
   present the revised draft for one confirmation. If they explicitly approve
   those edits and authorize continuing, apply them and proceed to style without
   another redundant confirmation. Do not ask about metadata or file mechanics.
   Approval applies to this manuscript only. Next, follow the required style-choice
   transition in [style-reference-to-spec.md](style-reference-to-spec.md): offer
   directions plus a template/description invitation if none has been chosen. Do
   not interpret “内容可以，继续” as permission to choose a style automatically.

## Page block

Use the canonical fields in [outline-template.md](outline-template.md):

```markdown
## P<n>
标题：<本页标题>
导语：<one framing sentence>
正文：
<visible copy, values, labels, table rows, or chart annotations>
```

For the default P1 title page, follow [outline-template.md](outline-template.md):
topic as title, an appropriate subtitle/core proposition as lead, and only relevant
known presenter/occasion/date information in the body. Retain the three labels;
optional fields may be empty when not needed. Do not fabricate metadata or force
body paragraphs onto the cover. Single content-slide, no-cover and preserved-page
requests override the default. Keep layout guidance in `style.md`, not in these fields.

## Completion check

- Page count, narrative role/occasion, audience and material status have been
  established by the user or explicit delegation before the full draft; the draft
  follows the agreed count and position.

- Every source page in scope maps to exactly one outline page unless the user agreed
  to split or merge pages.
- Title, lead, and body are distinct and all information to communicate is accounted for. The confirmed style later controls on-screen condensation and semantic graphics; keep the source snapshot unchanged.
- Units and qualifications that should appear on the slide remain in `正文`.
- Source tracking and uncertainty remain in working materials, not as manuscript
  review fields.
- The user has reviewed and approved the complete manuscript in chat before visual
  design begins. Only later, if a generation/checking tool needs a file, serialize
  that approved text verbatim to an internal `outline.md` input; do not create or
  deliver it as a stage-one review artifact.
