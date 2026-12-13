# Third-party visual direction resources

Imported on 2026-12-09 for visual direction discovery. Original notices are retained
under `assets/style-library/licenses/`. `provenance.json` records the pinned source
commit, original path, source URL, size and SHA-256 of every imported file. Imported
source files are unmodified; the Chinese catalog, gallery utility and integration
instructions are authored for easy-ppt.

| Source | Imported content | Commit | License |
|---|---|---|---|
| [Frontend Slides](https://github.com/zarazhangrui/frontend-slides) — Copyright (c) 2025 Zara Zhang | 34 `design.md` / `preview.md` pairs and selection index | `9906a34d640d2111f724544cbc50f7f130569ae1` | [MIT](assets/style-library/licenses/frontend-slides-MIT.txt) |
| [Beautiful HTML Templates](https://github.com/zarazhangrui/beautiful-html-templates) — Copyright (c) 2026 Zara Zhang | Upstream origin of the Frontend Slides bold template pack; original license retained | license checked at `e5e204fb1f3b06290846e7dcd7aceddabeceec8c` | [MIT](assets/style-library/licenses/beautiful-html-templates-MIT.txt) |
| [slide-maker](https://github.com/addsumtech/slides_maker) — Copyright (c) 2026 Leo-Lyu | 12 original sample JPG contact sheets and asset provenance note | `8e224efd5657fe7b5c3c495401a4c59d6e4d95fd` | [MIT](assets/style-library/licenses/slide-maker-MIT.txt) |

The slide-maker provenance note describes the fictional AI-generated photography
used in its own demonstrations. See [the retained note](assets/style-library/slide-maker/SOURCE-ASSETS.md).
The samples contain original demonstration text, subjects and illustrative values.
They are visual references, not evidence about a user, company, scientific result,
or real product, and are not editable PPTX components. Do not copy their content
into a user's manuscript or treat their pictures as documentary evidence.

Fonts named in design recipes are references only. The original visual-direction
import included no font binaries, photo libraries, browser runtimes or build engines.
The later native icon import is recorded separately below. Check actual font availability and preserve the applicable font
license if a later task distributes fonts. Reading a recipe does not establish
that its browser effects can be reproduced in editable PowerPoint.

## Native runtime reuse (v2)

The native runtime additionally includes the unmodified `_flat` helper extracted
from [slide-maker / deckkit.py](https://github.com/addsumtech/slides_maker/blob/8a928ef6a1fe952cb850716d840266ca7f179c65/skills/slide-maker/scripts/deckkit.py),
Copyright (c) 2026 Leo-Lyu, MIT. It removes inherited PowerPoint shape styles that
can create unwanted shadows. Source: commit `8a928ef6a1fe952cb850716d840266ca7f179c65`.
[Retained license](scripts/vendor/LICENSE-slide-maker.txt),
[provenance](scripts/vendor/provenance.json), [local helper](scripts/vendor/slide_maker_flat.py).

The journal starter palette is adapted from that commit's `vl_specs/journal.py`;
fonts, sizing and all semantic recipes are implemented for easy-ppt. The drafting
and poster profiles are new engineering/poster interpretations, not imported
upstream layout engines. No slide-maker environment installer, CJK text rewriting,
PyMuPDF dependency, complete Skill or sponsor gate was copied. The other upstream
projects discussed in the architecture note are evaluated alternatives, not runtime
dependencies. Existing reference-image provenance remains unchanged.

## Editable vector icons (v2.1)

Sixteen Lucide SVGs are imported at the pinned commit recorded in
[icon provenance](assets/icons/lucide/provenance.json). The original
[Lucide ISC license and Feather MIT notices](assets/icons/lucide/LICENSE) are
retained in full. `native-paths.json` is a geometric normalization of those local
SVGs for editable PowerPoint custom geometry; original SVGs are unchanged.
See [Lucide](https://github.com/lucide-icons/lucide). No JavaScript icon runtime,
font binary, screenshot or upstream Skill is needed to draw these icons.

## Executable design data and adapter (v3)

Six complete literal design manifests (editorial, soft, journal, drafting, poster,
broadsheet) and the editorial/soft image-layout fractions are normalized to JSON
from slide-maker commit `8a928ef6a1fe952cb850716d840266ca7f179c65`.
They are consumed by the native language adapter for palette/type/skin roles and
image-column proportions. The measured-points placement strategy is adapted from
`_points_led` (row/grid/stack trials and placing the measured block 40% into spare
room); `_hex`, `_lum`, `_contrast` are retained as small MIT helpers.

[Design provenance and hashes](assets/design-library/slide-maker/provenance.json),
[retained MIT license](assets/design-library/slide-maker/LICENSE).
Copyright (c) 2026 Leo-Lyu. The original source copyright applies to the imported
and adapted portions. Original manuscript examples, photos, bootstrap, dependency
installers, CJK text rewriting and complete upstream Skill are not executed.
Chinese sizing, relation semantics, content contract and native adapter are
implemented for easy-ppt; this is a scoped data/code reuse, not the entire upstream
layout engine or proof of arbitrary design fidelity.

## Weighted regions and graph geometry

`scripts/vendor/slide_maker_geometry.py` retains the unmodified `columns`, `vstack`,
`edge_point` and `_clip_segment` functions from
[slide-maker / deckkit.py](https://github.com/addsumtech/slides_maker/blob/c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6/skills/slide-maker/scripts/deckkit.py),
Copyright (c) 2026 Leo-Lyu, MIT. The upstream `GUTTER` default is retained.
[License](scripts/vendor/LICENSE-slide-maker.txt) and
[symbol hashes / adaptation scope](scripts/vendor/geometry-provenance.json).

The easy-ppt adapter converts pixel regions to/from the upstream geometry units,
assembles explicitly declared directed acyclic graphs with native editable nodes
and connectors, and arranges measured components and actual preview images in nested weighted or content-height regions. It uses
the existing Scene, backend and actual-file checks. The upstream bootstrap,
automatic installers, font/text rewriting, complete deckkit and full Skill are
not imported. Reading other upstream design guidance is distinct from copying
their implementation.

## Optional rendered composition cues

`scripts/vendor/slide_maker_cues.py` retains the unmodified `_load` and `cues`
functions and `SIDE=480` from
[composition_cues.py](https://github.com/addsumtech/slides_maker/blob/c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6/skills/slide-maker/scripts/composition_cues.py),
Copyright (c) 2026 Leo-Lyu, MIT. See
[license](scripts/vendor/LICENSE-slide-maker.txt) and
[extraction hashes](scripts/vendor/cues-provenance.json). NumPy is optional.
The adapter reads already rendered pages and reports cues; it does not import
upstream bootstrap, CLI or acceptance policies, and does not use these values
as an aesthetic gate.

The review controller invokes the installed macOS Seatbelt or Linux bubblewrap
OS sandbox tools; their implementation is not copied. The namespace/read-only
mount approach was checked against
[bubblewrap v0.11.0](https://github.com/containers/bubblewrap/tree/v0.11.0).
