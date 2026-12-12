> v3 新任务默认使用 [最小内容输入](content-input.md) 和 [执行风格与样板](executable-style.md)。本页保留 version:2 工程兼容；不要让新任务重复填写 recipe、relation、composition 或旧版多份记录。

# 本地生成

新任务使用 [v2 原生运行时](native-runtime.md)。重复工作由固定组件完成，不为每次任务重新写构图函数；具体命令与输入格式以该文档为准。

旧 `slides.html` 工程仍可用 `validate_deck.py`、`html2pptx.py` 转换，再运行 `render_pptx_preview.py` 看实际 PPTX。`verify_handoff.py` 继续支持原 v1 计划、布局与锚点参数。旧 HTML 只支持自身 schema 中的布局/样式，不承诺任意 CSS 无损转换。逐字保留和可编辑性要求仍然适用。
