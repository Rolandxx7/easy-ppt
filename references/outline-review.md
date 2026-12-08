# Slide Manuscript Review

The review artifact makes the manuscript easy to open, edit, and return before visual
design begins. It is an editable browser page that exports a revised `outline.md`.

## Fixed manuscript fields

Every page contains exactly three fields, in this order:

1. `标题` — the slide headline.
2. `导语` — the framing sentence or key takeaway.
3. `正文` — all remaining copy intended to appear on the slide.

Do not expose separate sources, unresolved questions, notes, layout labels, or status
fields in the review artifact. Keep research notes and provenance in `materials.md` or
the conversation. Ask a focused question for an essential missing fact before
presenting the manuscript; don't put `待确认` or similar placeholders in the review
fields.

## Render and hand back

1. Save the complete draft as `<主题>/outline.md` using
   [outline-template.md](outline-template.md).
2. Run from the skill root:

   ```bash
   python scripts/render_outline_review.py <主题>/outline.md
   ```

3. The script writes `<主题>/outline-review.html`. Give the user a clickable link to
   that file, labeled “查看和修改逐页内容”. Explain that they may simply reply with
   changes in chat; downloading and returning a file is optional. The page allows
   direct editing of all three fields, saves browser-local
   edits automatically, and downloads a revised Markdown file with the same three
   fields. The user can return the downloaded file or describe edits in chat.
4. Replace `outline.md` with the returned revision or apply the requested changes,
   regenerate the review page if it changed, and obtain one approval of the current
   complete manuscript before style. Follow [source-to-outline.md](source-to-outline.md)
   for restrained questions and recognition of approval. Do not repeat an approval
   already given or ask the user to confirm each page, metadata, or file mechanics.

The HTML review page is a convenience artifact, not the source of truth. The returned
`outline.md` remains canonical and is used by the presentation renderer and coverage
checkers.
