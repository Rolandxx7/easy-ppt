> v3 新任务默认使用 [最小内容输入](content-input.md) 和 [执行风格与样板](executable-style.md)。本页保留 version:2 工程兼容；v3 默认由 confirm_style.py --text 记录全局文字选择，无需样板锁；旧样板选择路径记录 style_selection 与样板锁，单独写 approved_sample 不算用户确认。不要让新任务重复填写 recipe、relation、composition 或旧版多份记录。

# 样板一致性 v2

候选和成品使用同一后端、同一页源规格、同一字体和 token。默认用最终原生 PPTX 生成代表性正文，再渲染给用户看。已有这张样板直接复用，不重复试制或确认。

```bash
python scripts/build_deck.py 主题/deck.json --pages 4 --output 主题/sample.pptx --lock-sample 主题/sample.lock.json
```

用户选定后把 `"approved_sample":"sample.lock.json"` 写入相对于 JSON 的路径。生成全稿时检查该页场景、主题与运行时哈希。不要从成品制作一个新基准，也不要覆盖不同的原锁。

锁检查的是可编辑对象实现是否相同。外部截图、图片或网页参考不能自动变成原生对象；仍需对照焦点、比例、构图、字体、配色及关键视觉。关键特征必须改变时展示替代样板，依据用户已有授权继续或取得选择。

旧任务的 `style-anchor.json` / `style-realization.json` 与 `style_anchor.py` 保留兼容，仅在检查旧项目或参考图区域绑定时按旧格式使用，不与 v2 场景锁强制叠加。没有真实渲染时明确还原未验证。
