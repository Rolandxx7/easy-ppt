# style.md 执行规范与样板复用

`style.md` 由智能体按本稿、参考与用户实际选择整理。easy-ppt-style 块执行全局视觉参数；新任务在同一 style.md 的逐页执行块中写 design，见[单一设计文档](design-document.md)；以下全局参数示例单独不能作为完整新稿。旧 content.json 仍兼容。用户不用填写JSON，见[逐页设计](page-design.md)。

```markdown
# 本次视觉方案
采用杂志排版：以标题与证据形成焦点，用开放分区保持细节可读。

~~~easy-ppt-style
{"language":"editorial","density":"comfortable"}
~~~
```

实际文件用三个反引号代替示例中的 `~~~`。新稿用 plan_deck.py --init 生成完整文档；以下命令只为旧 JSON 项目生成轻量全局参数文件：

```bash
python scripts/plan_deck.py --write-style editorial --output 主题/style.md
```

语言 `editorial / blueprint / signal` 分别执行杂志排版、技术图纸和重点海报设计数据。它们复用字体角色、色彩角色、组件外观和版式比例，同样的语义关系保持不变；具体构图由页级 design 选择，引擎检查文字量和空间是否可行。更多方向可用 overrides 调整或扩展语言适配器，不承诺任意参考可无损实现。

配置支持：

- `language`：执行语言。
- `density`：comfortable 或 dense；后者正文默认23px，必须在样板中实际校准，不以临时缩字解决溢出。
- `process_view` 保留旧稿的 outcome 默认策略；新稿由页级 design.layout 明确选择 outcome / horizontal / vertical / artifacts，页级选择优先。
- `ground`：该视觉语言支持的背景变体，见设计库manifest。更换背景也会检查对比度。
- `overrides`：background、ink、muted、accent、panel、rule、title_px、body_px、label_px、rule_px、font、display_font、series。颜色为六位HEX，字号为96dpi的px；具体字体须已安装。正文和辅助字对比至少4.5，强调色至少3。

新稿全局参数与逐页数据均在 style.md；旧 JSON 输入仍可引用 `"style":"style.md"` 或内联全局参数。复制文件或改变说明文字不改变执行基准；修改执行块会改变场景哈希。

## 从候选到全稿

```bash
python scripts/make_style_samples.py 主题/style.md --page 4 --directions 主题/directions.json --output-dir 主题/candidates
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

候选还可包含完整 `design`，覆盖同一代表页的构图。例如真实三步流程可分别声明 `{"message":"从材料到检查的顺序","layout":"horizontal","visual":{"kind":"diagram","refs":[1,2,3]}}` 与相同来源的 vertical 或 outcome。未提供时沿用原页 design。只改变设计，不改变正文、关系或来源；不使用任意坐标。代表页设计必须完整，其他草案页不阻止出样。

各候选有 `style.md`、原生 `sample.pptx`、实际PNG和 `sample.lock.json`；总览与 `sample-index.json` 记录A/B/C。也可 `--languages blueprint` 只出已定方向。默认选一张有代表性的正文，`--page` 可明确指定；不生成三套全稿。外部素材未就绪的其他页不阻止已准备好的样板渲染，已选页本身仍须完整校验。

**让选择在同一页上看得见。** 先从文稿或用户素材找视觉焦点，例如一张产品实图、一条趋势线或流程中的交接点。用 summary 交代第一眼看什么、视线如何移动、哪些细节退到图注，用 reason 简短写出适合的观看场景和取舍。三项都用同一页说明。用户在选配色时可以保留同一版式。没有真实产品截图时，原生对象只能称为产物示意。

例如说明“从草稿到作品”的正文，可以沿线依次读每一步，也可以让最终作品占半页，把前序产物放到侧边。根据该页信息选择能够执行的表达；没有依据的主次、虚构的素材或角色分工会误导读者。并列事实保持并列。

普通推荐中，程序比对同页内容对象、关系线的位置和文字尺度，略过仅换色或轻微挪动的近似候选。用户明确想比较同版配色时用 `--palette-variants`。用缩略图判断焦点是否突出、正文是否成片，用原图检查中文长句、图文对应、边缘对齐与留白。若候选仍显雷同，优先尝试另一种可执行构图；最终可展示两种有取舍的选择。审美判断留给实际看图的人和模型。

**展示前先看实际样板。** 将描述中的背景、字体气质、图文主次、构图与留白对应到执行参数；只写在说明文字里不会自动执行。发现“文字说深色、样板却浅色”等不一致，修正执行参数并用新目录重做，再推荐；不声称描述已经落实。

**做出候选之后等待用户。** 在对话中展示完整总览、各方向名称与本稿理由，并邀请回复字母、混合修改或发送参考；打开网页、生成文件、默认推荐都不算选择。“文稿可以，继续”只确认文稿。用户只上传模板时，仍需确认具体采用效果；已明确授权视觉代选时不重复问。

收到真实回复后，智能体记录所选项：

```bash
python scripts/confirm_style.py 主题/style.md --index 主题/candidates/sample-index.json --option B --evidence "实际视觉阶段回复与上下文"
```

程序将对应 style、代表页 design、lock 和一条 `style_selection` 写入原设计输入，核对本轮内容与样板。选另一方向可沿用同轮索引；文稿变化则先更新样板。自定义参考已获认可时使用 `--style 主题/style.md --sample 主题/sample.lock.json --evidence "实际确认"`；明确授权视觉代选且免样板选择时使用 `--style 主题/style.md --delegate --evidence "实际视觉授权"`。这些由智能体执行，用户只在对话中回答。记录不能证明引用的对话真实，模型须核对实际授权范围。

未确认只允许 `--preflight` 和 `--pages 单页` 样板；全稿生成及 `check_deck.py --require-full` 均检查视觉确认和样板绑定。即使只有一页，也不能把预览文件直接作为已确认交付。

选定后保持正文及执行参数相同。其余页面继续按关系生成，全稿可复用同页场景。关键视觉或该页内容改变时锁会拒绝静默漂移，保留原基准并出替代样板。

场景锁证明同源对象实现，不能证明参考图还原或审美优秀。最终还要看总览与有风险的单页。不要把网页草图、源作者样图或模型自己勾选的“通过”当成已确认的实际样板。
