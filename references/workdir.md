# Workspace Convention

Keep render-plan.json and content-review.json beside outline.md and style.md; see [content-expression.md](content-expression.md). The plan records source/style SHA256, information-to-object mapping and actual visible copy. Final review binds plan, PPTX and actual render image versions. Any rebuild requires a fresh real review, not merely regenerated hashes.

All artifacts for one deck live together in a single directory, normally named after
the topic. Keeping them together is what makes revisions safe: both validators read
`outline.md` from the same place, and a later handoff to a different renderer uses
the same source of truth.

```
<主题>/
├── outline.md      # internal snapshot of chat-approved text, only when tools need it
├── materials.md    # extracted source text, read-only input
├── style-preview.html # optional representative page for style review
├── 视觉候选.json    # current shared page, model-assessed style pool, ranked style IDs and actual images
├── 视觉方向对比.png # complete static overview, not a viewport screenshot
├── 视觉方向对比-assets/ # original candidate images, unchanged bytes
├── 视觉方向对比.choices.json # stable A/B/C registry for interpreting chat replies
├── 视觉方向对比.html # optional responsive preview; zoom only, no submission
├── style.md        # visual source of truth (stage 2, user confirmed)
├── render-plan.json # model-authored information → objects and visible copy
├── layout.json     # style-derived page regions, group anchors/scale and spacing
├── layout-report.json # measured final PPTX object bounds; not an optical balance score
├── content-review.json # actual render information/style review, bound to final versions
├── components.json # durable component definitions and page bindings
├── style-assets/   # reference images and required reusable assets
├── component-sample.pptx # editable representative component sample
├── component-preview/ # images rendered from that sample
├── style-qa.md     # per-page aesthetic checks against approved direction and sample
├── component-build.md # implementation mapping, commands, and verification state
├── build_slides.py # local HTML component builder, when used
├── build_deck.py   # local python-pptx component builder, when used
├── slides.html     # intermediate, local path only
├── preview.html    # local HTML layout sketch, not the final PPT rendering
├── pptx-preview/   # page images rendered from final 演示标题.pptx
└── 演示标题.pptx       # final deliverable
```

## Final filename

Name the final presentation after its content: prefer the user's requested filename;
otherwise use a short, recognizable deck title, such as `产品方案汇报.pptx` or
`产品经理面试介绍.pptx`. Choose it without adding a confirmation question. The
`演示标题.pptx` filename in command examples is a placeholder for this actual title,
not a fixed output name. Avoid generic names such as `deck.pptx`, `output.pptx` or
`slides.pptx` for user delivery. Remove path separators and unsupported filename
characters; quote file paths in commands. When needed, use a version suffix to avoid
overwriting another deliverable. Use the same chosen path for generation, final PPTX
readback, rendering and the download link; intermediate filenames can stay technical.
For the local converter, pass the output path explicitly rather than relying on the
input HTML basename. If a native tool exports a generic filename, rename or save it
under the chosen title before verification and delivery.

Rules:

- Stage-one manuscript review happens as text in chat. Do not create manuscript
  files or review HTML at that stage. Create internal `outline.md` only later when
  generation/validation requires it; copy the latest chat-approved text exactly.

- Create this directory when the user starts a deck. Keep generated artifacts together here.
- Source materials may live anywhere the user keeps them; they are read-only inputs.
  Extracted text goes into `<主题>/materials.md`.
- `outline.md`, `style.md`, `components.json`, required `style-assets/`, and reusable
  builder sources are durable assets. Component samples and previews are generated
  artifacts; keep their verification status in `component-build.md`. Follow
  [component-library.md](component-library.md) for the component lifecycle.
  `style-preview.html`,
  `slides.html`, `preview.html`, and `pptx-preview/` are generated artifacts.
  Regenerate affected outputs whenever the manuscript, style, component definitions,
  assets, or builder implementation changes. `preview.html` is
  only an HTML layout sketch; `pptx-preview/` is rendered from the final PPTX. A style
  preview is optional and uses real manuscript copy, never workflow labels or preset names.
- When a native presentation tool is available, the agent invokes it with `outline.md`
  and `style.md`, then saves or exports its result as `演示标题.pptx` here and checks it
  with `verify_handoff.py`. If no native tool is available, the agent builds the deck
  locally; see `local-generation.md`.
- Never edit a rendered artifact to fix content or style. Change the corresponding
  source, then regenerate.
- If approved information, conclusions, argument order or page count changes, update `outline.md` and get
  user approval before regenerating the final presentation.
