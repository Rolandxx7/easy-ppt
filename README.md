# Easy PPT

[中文](README.zh-CN.md)

A skill that guides users through a new or substantially revised editable
presentation in three reviewable stages: a slide-by-slide manuscript, an explicit
`style.md`, and an editable PowerPoint. It supports source tracking, style extraction,
and delivery QA.

The approved manuscript defines information and logic, not mandatory on-screen paragraphs. The style proposal demonstrates the degree of condensation and semantic graphics. Without contrary preferences, **semantic infographics** are a default recommended candidate. The model maps source information to editable objects in `render-plan.json`; code checks final visible copy against that plan. Actual PPTX renders require a separate model information/style review—mapping coverage is not semantic proof. See [content expression](references/content-expression.md).

Style-derived page regions, content scale/anchors and peer spacing are checked against actual PPTX objects. Condensation triggers recomposition. Geometry checks complement rendered optical-balance review and preserve intentional top alignment/asymmetry. See [page composition](references/layout-composition.md).

## Why This Skill Exists

Asking a model to "make a deck" directly often lets content, style, and delivery
drift at the same time. This skill separates the work into three reviewable stages:
decide what each slide says, decide how it looks, then generate an editable deck.

This skill makes that upstream process explicit and produces two artifacts —
`outline.md` (content) and `style.md` (visual language). A native presentation tool
then acts as a renderer instead of an author. When no native tool is available, the
skill generates the deck locally. The skill does not compete with native
visual quality; it supplies what native tools never ask for.

## What It Does

- Determines **who is speaking, to whom, and in what setting** before writing anything —
  internal material uses a collaborative tone, external material a value-driven tone
- Uses a short outline to organize longer decks, without making it a separate
  confirmation gate for every task
- Writes a **complete slide-by-slide content manuscript** (`outline.md`): the text
  content each page should present — titles, bullets, numbers, tables, key lines —
  with no speaker script. `style.md` then defines how text and graphics are balanced
  on each page — text-heavy with little graphics, or graphic-heavy with little text,
  depending on the chosen style. Text is not automatically converted into graphics
- Starts from the user's topic, with related source materials when available; if the
  user provides no further context, asks targeted questions and helps organize the
  answers into a complete slide-by-slide manuscript. The user does not need to write
  page copy first
- Provides visual checks and concrete rules; previews and multiple proposals are
  used when the style is unclear or the user asks to compare
- Includes a **management-report style guide** (color tokens, type scale, semantic
  infographics, layout prototypes, STAR narrative) for business and technical decks
- Sources visual style from user preferences, templates, or research and captures
  it in an explicit `style.md`
- Delivers an editable deck with text, charts, tables, and diagrams as native objects
  where supported; the local converter is a constrained fallback
- Verifies ordered copy against the final PPTX, renders final pages for visual QA,
  and uses strict geometry checks before local conversion; the HTML preview is a
  layout sketch
- Keeps content and style as separate single sources of truth, so revisions never
  drift even when a different renderer is used later

## Quick Start

```bash
# Recommended: let the Skills CLI select the target agent's supported install directory
npx skills add Rolandxx7/easy-ppt
```

For a shared project-level manual install, place this skill folder at
`.agents/skills/easy-ppt/` so `SKILL.md` is at
`.agents/skills/easy-ppt/SKILL.md`. The Skills CLI can instead install into
the directories used by the selected agent(s). Use its `--agent` and `--global`
options when you need a specific agent or user-wide installation.

Then ask naturally:

- *"帮我做一份给客户看的产品介绍 PPT"*
- *"从零生成一份 15 分钟的内部分享演示文稿"*
- *"create a presentation for my project from scratch"*

The assistant checks the materials and goal, fills essential gaps with a few
questions when needed, presents the complete title, lead and body of each slide
as chat text for edits and approval, confirms the visual plan recorded in `style.md`, then
generates and reviews the editable deck. You do not need to write
the page-by-page manuscript first.

## Workflow

The manuscript intake uses plain language and existing materials first. Ask only
for missing essentials: slide count, narrative perspective, audience and available
source content. Settle these in a brief intake exchange before drafting the
complete page content for a single review. Users can request changes in chat;
knowledge of AI prompts or Markdown files is not required.

| Step | Output | Gate |
|---|---|---|
| 1 Slide-by-slide manuscript | title, lead, and body per slide as chat text; no review file | user confirms the complete manuscript in chat |
| 2 Style specification | guide text/graphics balance, reading density and overall feel; accept descriptions or template references; agent writes `style.md` | user approves a plain-language visual plan and sample when needed |
| 3 Editable PowerPoint | native component when available; otherwise generated locally by the skill | delivery QA |

Image ideation uses available host image tools when useful; without them, build
the single-page candidates through host slides or local code. Image sketches do not
replace visual approval or the final editable PPTX and its actual render checks.

## Visual Direction References

Includes 34 open-source design recipes and 12 original-author sample images, a
Chinese metadata catalog, and an offline shortlisted gallery utility. Actual candidates are packaged as an uncropped static overview, byte-identical originals and a stable A/B/C registry. The optional HTML stacks on narrow screens and supports zoom only; the agent guides and interprets actual chat replies (including mixed directions and edits), rather than treating local clicks as submitted choices. Show only
relevant options; user references and custom styles remain welcome. Source samples
are not the user's content or proof of editable PPTX fidelity. Build a real-copy
sample after selection. See [third-party notices](THIRD_PARTY_NOTICES.md).

## File Structure

```
easy-ppt/
├── SKILL.md                 # Thin entry point: routing, gates, QA, boundaries
├── README.md / README.zh-CN.md
├── LICENSE                  # MIT
├── references/              # Read on demand
│   ├── visual-taste.md      # Visual checks and optional preview guidance
│   ├── management-report-style.md  # Vertical spec: color tokens, type scale, semantic infographics, layout prototypes
│   ├── content-workflow.md  # Narrative positioning, argument, action titles
│   ├── source-to-outline.md # Turn topic and materials into a three-field manuscript
│   ├── outline-review.md    # In-chat manuscript review procedure
│   ├── local-generation.md  # Skill-owned local PPT generation procedure
│   ├── handoff.md           # Direct generation with a native presentation component
│   ├── rendering-contract.md # Model and code responsibility boundary
│   ├── outline-template.md  # Per-page manuscript template and writing rules
│   ├── style-reference-to-spec.md # Fixed procedure for turning references into style.md
│   ├── slide-patterns.md    # HTML schema, per-slide patterns, style.md format
│   ├── style-presets.md     # Eleven complete converter-safe style specs
│   └── workdir.md           # Artifact directory convention
├── scripts/
│   ├── extract_materials.py # docx / pptx / pdf / txt / md / html → text
│   ├── extract_style.py     # Dominant hex extraction from a reference image
│   ├── html2pptx.py         # Constrained slide-HTML → editable .pptx
│   ├── validate_deck.py     # Overlap / overflow / coverage + browser preview
│   ├── verify_handoff.py    # Compare final PPTX text with outline.md
│   ├── render_pptx_preview.py # Render final PPTX pages to PNG for visual QA
│   └── render_outline_review.py # Legacy optional review renderer; not used by default
└── tests/                   # Automated script tests
    └── test_*.py
```

All artifacts for one deck live in a single `<主题>/` directory; see
`references/workdir.md`.

## Testing

```bash
python -m unittest discover -s tests -v
```

## Dependencies

```bash
pip install python-pptx beautifulsoup4 lxml pillow
pip install python-docx pypdf
```

Python 3.9+. The native-component route can run without local rendering scripts. The
local route uses the bundled scripts; final PPTX image previews additionally require
LibreOffice and Poppler, unless the host can render PPTX pages directly.

## Background

The workflow draws on the pyramid principle (conclusion first, framework before
detail), action-title / ghost-deck testing from analytical presentation practice,
and the separation of content and style into independent sources of truth.
The aesthetic rulebook and the eleven style presets are expressed as
converter-safe, solid-fill-only equivalents.

## License

MIT — free to use, adapt, and share.
