# Easy PPT

**Review the detailed manuscript, choose a real visual sample, then generate editable PowerPoint.**

By [dipdip](https://github.com/Rolandxx7) · [中文](README.md) · [MIT](LICENSE)

Users review the complete manuscript in chat. Each slide uses the structure its content needs: a claim, process, comparison, evidence or explanation. Titles and leads are optional. Existing choices and delegated decisions are respected.

```bash
npx skills add Rolandxx7/easy-ppt
```

Version 3 reduces the model's technical burden. It supplies semantic content and source references using pairs, steps, metrics, charts and other actual relationships. A deterministic adapter resolves component roles, typography, geometry and measured layout choices. It never invents causal relationships or data to make a diagram.

Executable editorial, blueprint and signal languages consume pinned open-source palette/type/skin manifests and image-column proportions. Editable vector icons, specific artifact illustrations, native charts/tables and semantic diagrams are reusable capabilities. The supported library has limits; it does not reproduce arbitrary designs or import entire upstream Skills.

Samples and final slides use the same native backend. `style.md` contains one executable JSON block. Approved sample locks reject visual drift. Independent contracts check actual text, values, fonts, geometry, vectors and inherited effects. 40px explicitly becomes 30pt. Mechanical checks do not establish semantic completeness or aesthetic quality: inspect actual renders and the contact sheet.

Python 3.9+, python-pptx and Pillow are required for native generation. Optional extraction/legacy dependencies are listed in [requirements.txt](requirements.txt). Actual previews require LibreOffice, Poppler and installed fonts.

```bash
python scripts/plan_deck.py --init topic/outline.md --output topic/content.json
# Review content relationships before using the scaffold; its style is provisional.
python scripts/make_style_samples.py topic/content.json --page 4 --output-dir topic/candidates
# Reference the selected style and lock after the actual choice or prior delegation.
python scripts/build_deck.py topic/content.json --output topic/presentation.pptx
python scripts/check_deck.py topic/presentation.pptx --require-full
python scripts/render_pptx_preview.py topic/presentation.pptx --contact-sheet
python -m unittest discover -s tests
node tests/test_style_gallery_client.js
python tests/validate_design_pipeline.py --output /tmp/easy-ppt-validation
```

[Semantic input](references/content-input.md) · [Model playbook](references/model-playbook.md) · [Executable styles](references/executable-style.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

The integration suite executes four manuscript types across three visual languages: twelve complete decks, 87 pages, actual samples, native-object checks, real renders and page caches. This is a local contract/runtime validation, not an invocation or benchmark of Hy4/WorkBuddy. Legacy version-2 decks and HTML tools remain compatible. WorkBuddy is an external comparison baseline only.
