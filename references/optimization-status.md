# 3.6.1 开发范围与验证入口

3.6.1 明确阶段与职责：逐页详细文稿确认后，用户选择整套 PPT 的全局视觉语言，模型在该约束内自主设计各页；代表页是风格应用示范，其布局不固化到全稿。修复其他页仍为来源 draft 时阻断代表页样板与确认的问题，完整生成仍拒绝未设计页。新增原生流程验证：先做代表页并记录全局选择，再完成另一种构图的页面，沿用原全局记录与代表页锁完成全稿。此修复验证流程，不新增审美优胜结论。

本次 227 项测试、Skill 元数据与差异检查通过。新流程测试生成实际原生样板和两页成品，并回读检查；样板发布环节在该自动测试中被替换，不把它称为新一轮全稿实际渲染或普通模型审美实验。3.6.0 的真实整稿与匿名对照记录继续保留。

## 3.6.0 表达流程与完整制作验证

本轮调整创作流程与表达边界：默认初始化只列来源，模型先选择页面任务和实际证据，再构建完整原生 canvas 或复用区域组件。新增原生轮廓、路径填充、显式叠放和实际层级/几何回读；单一 style.md、来源检查、共享后端、原区域接口与旧输入继续保留。

方法参考固定版本 slide-maker、PPT Master 与 Anthropic PPTX，见[上游记录](upstream-reuse.md)。原生画面接口见[说明](authored-pages.md)，创作和语义复核见[设计流程](design-process.md)。没有为本次材料另写 PPTX 生成器。

维护检查共 225 项测试通过，另完成 JavaScript 样板交互及 Skill 元数据检查。新增完整 PPTX 对照工具 compare_decks.py，统一实际渲染、逐页并排、原生文字/对象清单、实际 PDF 字体和摘要，不输出自动审美分数。

效果验证采用同一冻结文字材料、相同任务与权限、新上下文默认模型分别完成旧版与候选版 10 页；实际保存完整初稿，另由匿名独立模型审阅 30 张页图。初稿有实质表达改善，也有 P5/P7 的无依据串行关系及 P8/P9 空间问题，未被机械检查发现。因此本轮继续保留初稿、审阅反馈与模型修订，分别报告；不能宣称默认生成已经全面优于 Workbuddy。条件、逐页结果与边界见[完整生成对照](design-workflow-benchmark.md)。

## 3.5.0 历史工程验证

本轮完成优化计划中的开发项。原介绍稿的重做、Workbuddy 同内容对照及最终视觉判断由实际成品验收完成；代码和测试结果不签发“整体效果超过参考”的结论。

| 计划项 | 开发结果 | 验证入口 |
|---|---|---|
| 模型逐页设计控制 | design 的目标、构图、焦点、载体与来源可执行；不支持或空间不足直接报错 | test_page_design.py |
| 单一设计来源 | style.md 合并全局参数、逐页内容与设计；旧 JSON 兼容与迁移 | test_design_document.py |
| 稳定性与图标职责 | 显式语义图标、名称及同组完整性、原生对象和实际落图检查 | test_icon_planning.py |
| 主次及从属信息 | claim/notes、points/notes、主次布局、真实对象与说明可组合 | test_points_notes.py、test_nested_regions.py |
| 通用区域接口 | row/column/component 可嵌套；组件 ID 引用、权重、内容高度、显式 min-content 分配 | test_nested_regions.py |
| 区域内组件 | 同一绘制与测量路径、独立对象命名、页级标题/页脚、所属区域检查 | test_nested_regions.py |
| 页角色与本页样式 | 全局→角色→本页；背景、字号、边距、页脚进入场景、后端及回读 | test_nested_regions.py |
| 真实关系与绑定条件 | 显式汇聚/分支；节点/边条件用配对序号，保持业务拓扑 | test_composition_adapters.py、test_nested_regions.py |
| 自动构图比较 | 兼容兜底比较所有可行候选，记录断行、组高、空槽及空间依据；模型显式选择优先 | test_design_quality.py |
| 实际设计风险 | 根据最终 PPTX 的文字、字体、几何和载体报告风险；compose 重复检查按内部结构区分 | test_design_quality.py |
| 内容重叠检查 | 从实际对象核对文字、图片、表格、图表的非预期交叠；保留背景容器和关系线 | test_design_quality.py、全量 native/visual 测试 |
| 可选页图统计 | 原样复用 slide-maker cues，验证本轮 PPTX/PNG 来源与摘要；只报告不评分验收 | review_design.py、validate_review_pipeline.py |
| 样板与成品一致 | 候选区域和页样式选定后写回来源；来源、场景、锁、运行时和预览缓存共同核对 | test_design_document.py、test_nested_regions.py |
| 制作/验收执行边界 | 调用现有 Seatbelt/bubblewrap；限制写入、隐藏保护区、离线运行、缺后端失败 | test_review_isolation.py |
| 冻结验收与原始要求 | 控制端冻结代码、文稿、必要文字、数值、参考及标准；从提交快照独立回读 | test_review_isolation.py |
| 回执与失败留存 | 独立轮次、排他创建、冻结结果、失败及超时日志；无自动覆盖 | test_review_isolation.py |
| 实际全稿与匿名对照 | 冻结渲染器从本轮 PPTX 出全套 PNG，匿名 A/B，仅控制端保留映射 | validate_review_pipeline.py |
| 五维意见记录 | 固定关键页及五维条件，记录外部控制端提供的意见；无判断保持 pending | validate_review_pipeline.py |
| 跨主题回归 | 产品介绍、经营复盘、技术方案、密集文稿 × 三种语言，实际生成/检查/渲染和缓存 | validate_design_pipeline.py |

## 维护验证结果

- 214 项单元/集成测试通过。
- JavaScript 样板交互测试、Skill 元数据验证、单一设计示例预检通过。
- 隔离完整流程在 macOS 实际运行：受限生成、冻结核对、LibreOffice/Poppler 渲染、匿名对照、可选 cues、必要文字丢失后的失败回执。
- 旧稿回归覆盖 12 组、87 页；每组检查原生对象、设计契约、实际渲染及未改变页面缓存。

验证输出由脚本生成到新目录，不把机器私有路径、原始用户文档或合成判断当作正式成品提交。历史测试中的期望调整只针对被替换的自动兜底行为和新增风险提示，显式构图、图标对齐、来源及失败检查继续保留。

## 已知运行边界

- 这次完成的是开发与工程验证。原介绍稿和 Workbuddy 的统一条件审美比较尚未完成。
- 原生生成仍跨宿主；OS 隔离新增入口在 macOS 验证，Linux bubblewrap 需目标环境具备用户命名空间权限，Windows 未提供这个隔离后端。
- 必须从外部控制端启动受限制作命令，才能形成该进程边界；桌面代理的其他无限制工具不会被这个脚本自动改造成沙箱。
- 风险阈值、估算断行和像素统计用于定位看图对象；不能自动断定语义正确、审美胜出或真实人工身份。
- 当前实际渲染验证使用 LibreOffice/Poppler；PowerPoint/WPS 的最终显示效果由目标查看器另验。

可直接执行的命令、固定要求格式和控制端职责见 [质量报告与隔离验收](quality-review.md)。区域组合输入见 [接口](region-composition.md) 和 [可运行示例](../examples/nested-regions/style.md)。
