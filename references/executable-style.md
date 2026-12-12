# style.md 执行规范与样板复用

`style.md` 由智能体根据本稿、参考与用户实际选择整理。只有一个 `easy-ppt-style` 块是执行参数，其他文字解释视觉方向、依据、例外与确认，不让普通用户填写JSON。

```markdown
# 本次视觉方案
采用杂志排版：以标题与证据形成焦点，用开放分区保持细节可读。

~~~easy-ppt-style
{"language":"editorial","density":"comfortable"}
~~~
```

实际文件用三个反引号代替示例中的 `~~~`。可用命令生成：

```bash
python scripts/plan_deck.py --write-style editorial --output 主题/style.md
```

语言 `editorial / blueprint / signal` 分别执行杂志排版、技术图纸和重点海报设计数据。它们复用字体角色、色彩角色、组件外观和版式比例，同样的语义关系保持不变；构图会按文字量和关系选择。更多方向可用 overrides 调整或扩展语言适配器，不承诺任意参考可无损实现。

配置支持：

- `language`：执行语言。
- `density`：comfortable 或 dense；后者正文默认23px，必须在样板中实际校准，不以临时缩字解决溢出。
- `ground`：该视觉语言支持的背景变体，见设计库manifest。更换背景也会检查对比度。
- `overrides`：background、ink、muted、accent、panel、rule、title_px、body_px、label_px、rule_px、font、display_font、series。颜色为六位HEX，字号为96dpi的px；具体字体须已安装。正文和辅助字对比至少4.5，强调色至少3。

最小输入在 content.json 中引用 `"style":"style.md"`；也可临时内联配置用于草拟。复制文件或改变说明文字不改变执行基准；修改执行块会改变场景哈希。

## 从候选到全稿

```bash
python scripts/make_style_samples.py 主题/content.json --page 4 --directions 主题/directions.json --output-dir 主题/candidates
```

普通推荐先由模型根据本稿写 directions.json，通常三个方向：

```json
{
  "directions": [
    {"name":"本稿视觉方案名", "summary":"构图、字体、图形、留白与色彩的可感知特点",
     "reason":"本稿具体内容/受众为何适合", "recommended":true,
     "style":{"language":"editorial","density":"comfortable"}}
  ]
}
```

实际文件补齐本轮方向，不复制示例占位文字。方案可以使用同一执行语言并调整参数，也可以使用不同语言；以真实视觉差异为准。程序拒绝用“可编辑”命名风格。`--directions` 与 `--languages` 二选一；后者用于明确指定内置方向，不是自动推荐菜单。所有方向都采用可编辑对象。

各候选有 `style.md`、原生 `sample.pptx`、实际PNG和 `sample.lock.json`；总览与 `sample-index.json` 记录A/B/C。也可 `--languages blueprint` 只出已定方向。默认选一张有代表性的正文，`--page` 可明确指定；不生成三套全稿。外部素材未就绪的其他页不阻止已准备好的样板渲染，已选页本身仍须完整校验。

**展示前先看实际样板。** 将描述中的背景、字体气质、图文主次、构图与留白对应到执行参数；只写在说明文字里不会自动执行。发现“文字说深色、样板却浅色”等不一致，修正执行参数并用新目录重做，再推荐；不声称描述已经落实。

**做出候选之后等待用户。** 在对话中展示完整总览、各方向名称与本稿理由，并邀请回复字母、混合修改或发送参考；打开网页、生成文件、默认推荐都不算选择。“文稿可以，继续”只确认文稿。用户只上传模板时，仍需确认具体采用效果；已明确授权视觉代选时不重复问。

收到真实回复后，智能体记录所选项：

```bash
python scripts/confirm_style.py 主题/content.json --index 主题/candidates/sample-index.json --option B --evidence "实际视觉阶段回复与上下文"
```

程序将对应 style、lock 和一条 `style_selection` 写入原 content.json，核对本轮内容与样板。选另一方向可沿用同轮索引；文稿变化则先更新样板。自定义参考已获认可时使用 `--style 主题/style.md --sample 主题/sample.lock.json --evidence "实际确认"`；明确授权视觉代选且免样板选择时使用 `--style 主题/style.md --delegate --evidence "实际视觉授权"`。这些由智能体执行，用户只在对话中回答。记录不能证明引用的对话真实，模型须核对实际授权范围。

未确认只允许 `--preflight` 和 `--pages 单页` 样板；全稿生成及 `check_deck.py --require-full` 均检查视觉确认和样板绑定。即使只有一页，也不能把预览文件直接作为已确认交付。

选定后保持正文及执行参数相同。其余页面继续按关系生成，全稿可复用同页场景。关键视觉或该页内容改变时锁会拒绝静默漂移，保留原基准并出替代样板。

场景锁证明同源对象实现，不能证明参考图还原或审美优秀。最终还要看总览与有风险的单页。不要把网页草图、源作者样图或模型自己勾选的“通过”当成已确认的实际样板。
