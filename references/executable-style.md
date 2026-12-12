# style.md 执行规范与样板复用

`style.md` 由智能体根据本稿、参考与用户实际选择整理。只有一个 `easy-ppt-style` 块是执行参数，其他文字解释视觉方向、依据、例外与确认，不让普通用户填写JSON。

```markdown
# 本次视觉方案
采用编辑排版：以标题与证据形成焦点，用开放分区保持细节可读。

~~~easy-ppt-style
{"language":"editorial","density":"comfortable"}
~~~
```

实际文件用三个反引号代替示例中的 `~~~`。可用命令生成：

```bash
python scripts/plan_deck.py --write-style editorial --output 主题/style.md
```

语言 `editorial / blueprint / signal` 分别执行来自固定开源版本的编辑排版、技术图纸和重点海报设计数据。它们复用字体角色、色彩角色、组件外观和版式比例，同样的语义关系保持不变；构图会按文字量和关系选择。更多方向可用 overrides 调整或扩展语言适配器，不承诺任意参考可无损实现。

配置支持：

- `language`：执行语言。
- `density`：comfortable 或 dense；后者正文默认23px，必须在样板中实际校准，不以临时缩字解决溢出。
- `ground`：该开源语言支持的背景变体，见设计库manifest。更换背景也会检查对比度。
- `overrides`：background、ink、muted、accent、panel、rule、title_px、body_px、label_px、rule_px、font、display_font、series。颜色为六位HEX，字号为96dpi的px；具体字体须已安装。正文和辅助字对比至少4.5，强调色至少3。

最小输入在 content.json 中引用 `"style":"style.md"`；也可临时内联配置用于草拟。复制文件或改变说明文字不改变执行基准；修改执行块会改变场景哈希。

## 从候选到全稿

```bash
python scripts/make_style_samples.py 主题/content.json --page 4 --output-dir 主题/candidates
```

默认三个候选，各自有 `style.md`、原生 `sample.pptx`、实际PNG和 `sample.lock.json`；总览与 `sample-index.json` 记录A/B/C。也可 `--languages blueprint` 只出已定方向。默认选一张有代表性的正文，`--page` 可明确指定；不生成三套全稿。外部素材未就绪的其他页不阻止已准备好的样板渲染，已选页本身仍须完整校验。

收到实际选择或已有授权后，在原content.json引用选中style和lock；保持正文及执行参数相同。其余页面继续按关系生成，全稿可复用同页场景。关键视觉或该页内容改变时锁会拒绝静默漂移，保留原基准并出替代样板。

场景锁证明同源对象实现，不能证明参考图还原或审美优秀。最终还要看总览与有风险的单页。不要把网页草图、源作者样图或模型自己勾选的“通过”当成已确认的实际样板。
