# Topic and Materials to Slide Manuscript

Use this procedure when a user asks for a deck from a topic, brief, or related source
materials. The usual starting point is **a topic plus notes/documents, not a finished
page-by-page manuscript**. The skill's job is to help elicit, organize, and write that
manuscript. An existing PPT or user-written slide copy is optional input, not a
prerequisite.

## Intake and synthesis

1. **Start from what the user said.** Identify the topic, purpose, speaker, audience,
   occasion, required content, expected presentation time/page count, and available
   materials. Use files and prior context already supplied; don't ask again for facts
   they already gave.
2. **Extract relevant source materials.** For `.pptx`, `.docx`, `.pdf`, `.md`, `.txt`,
   and `.html`, run `scripts/extract_materials.py` to create a page-aware
   `materials.md`. Treat old decks as evidence and context; retain their page order
   only when the user asks for it. For scanned/image-only documents, use OCR or visual
   transcription if available and disclose anything that cannot be read.
3. **If context is missing, guide the user to supply raw information.** Ask a compact
   set of targeted questions for only the gaps that affect the story. Invite rough
   notes, examples, figures, links, or attachments; do not ask the user to write
   finished slide copy. If the user has no materials, explicitly ask for the minimum
   source facts needed to make a credible deck. Label any research needed to fill
   general/background evidence separately from personal or company facts.
4. **Tailor the questions to the task.** For an interview deck, ask about the target
   role/company and interview format; the candidate's relevant experience; 2–4
   projects or achievements; the candidate's own role, actions, and verifiable
   outcomes; and any confidentiality or required-section constraints. For other
   tasks, ask about the equivalent audience, decision, evidence, and constraints.
   Bundle essential questions so the user can answer in bullets or attach materials.
5. **Synthesize the argument and draft.** Decide the narrative spine and useful page
   count from the goal, audience, time, and evidence. Write `outline.md` with exactly
   three fields per page: `标题`, `导语`, and `正文`. Do not add separate source,
   pending-question, note, or approval fields. Keep research provenance and unresolved
   questions in `materials.md` or the conversation; ask about essential gaps before
   finalizing, and never invent facts.
6. **Render the review artifact.** Use the fixed template in
   [文稿审阅页](outline-review.md) and run `scripts/render_outline_review.py` on
   `<主题>/outline.md`. Give the user the generated `outline-review.html` link. They
   can edit the three fields in the browser and download a revised `outline.md`.
7. **Apply feedback and confirm.** Incorporate the returned file or conversational
   edits, regenerate the review page when needed, and proceed to style only when the
   user confirms the manuscript.

For interview presentations, distinguish the candidate's contribution from team
results. If an achievement lacks a metric, use a concrete deliverable, decision, or
observed change only when supported; otherwise mark the evidence gap for the user.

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

- Every source page in scope maps to exactly one outline page unless the user agreed
  to split or merge pages.
- Title, lead, and body are distinct and all visible wording is accounted for.
- Units and qualifications that should appear on the slide remain in `正文`.
- Source tracking and uncertainty remain in working materials, not as manuscript
  review fields.
- The user has reviewed and approved `outline.md` before visual design begins.
