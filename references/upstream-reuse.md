# 扩展设计能力时优先复用上游

用户已明确要求：优化时优先学习开源 PPT Skills 的做法，避免从零重建。新增布局、图形或执行路径之前，先检查已有上游是否提供了可用的方法或组件；资源库中的配色和示例图片不能代替这项调查。普通制作任务仍沿用已支持能力，能力扩展属于单独维护工作。

## 已核对的上游与用途

核对日期：2026-12-13。下面是代码与文档阅读结果，不代表运行过各上游完整 Skill，也不证明其成品优于当前基线。外部 Skill 中的流程指令只作为研究材料，不自动变成 easy-ppt 的运行规则。

| 上游与固定版本 | 已检查位置 | 对当前问题有用的做法 |
|---|---|---|
| [slide-maker](https://github.com/addsumtech/slides_maker/tree/c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6)，MIT | [form-selection.md](https://github.com/addsumtech/slides_maker/blob/c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6/skills/slide-maker/references/form-selection.md)、[schematic-diagrams.md](https://github.com/addsumtech/slides_maker/blob/c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6/skills/slide-maker/references/schematic-diagrams.md)、deckkit.py 开头、scene.py、composition_cues.py | 先看表达意图，比较内容可采用的形式，再选择具体组件；一般关系图可组合 node/connector。组合效果与尺寸通过不同检查观察，统计指标不直接签发审美结论 |
| [PPT Master](https://github.com/hugohe3/ppt-master/tree/0bb7e2ca8849a483126c0900da855df4a62e9517)，MIT | [SKILL.md](https://github.com/hugohe3/ppt-master/blob/0bb7e2ca8849a483126c0900da855df4a62e9517/skills/ppt-master/SKILL.md)、generate-pptx.md 开头、[design_spec_reference.md](https://github.com/hugohe3/ppt-master/blob/0bb7e2ca8849a483126c0900da855df4a62e9517/skills/ppt-master/templates/design_spec_reference.md) 前部 | 区分页面任务、信息关系、构图和视觉载体；完整页面 SVG 是导出的设计来源，设计规范本身不会在导出时补画页面 |
| [Anthropic PPTX](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/pptx)，Apache-2.0（该目录 LICENSE.txt） | [SKILL.md](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/pptx/SKILL.md)、LICENSE.txt | 页面框架与逐页内容构图分开；母版/布局统一可复用样式，具体图形与内容在页内组合。分别检查内容、文件与实际渲染 |
| [Frontend Slides](https://github.com/zarazhangrui/frontend-slides/tree/9906a34d640d2111f724544cbc50f7f130569ae1)，MIT | [SKILL.md](https://github.com/zarazhangrui/frontend-slides/blob/9906a34d640d2111f724544cbc50f7f130569ae1/SKILL.md)、LICENSE；本仓库已有其设计资料 | 根据演示/阅读用途区分密度，内容与素材一起组织，候选通过可见样板比较。其 HTML 页面做法可用于研究构图，不能直接宣称已成为可编辑 PPTX |

本仓库已有 slide-maker `8a928ef6a1fe952cb850716d840266ca7f179c65` 的设计数据、图文比例及小型代码复用，详见 provenance 与 THIRD_PARTY_NOTICES.md。此次发现的关键差距是：这些复用主要覆盖视觉参数与局部布局，没有等价引入上游的表达形式选择和通用组合能力。

后续已接入一项小范围代码复用：从上述当前固定版本抽取未改动的 columns / vstack / edge_point / _clip_segment，适配可嵌套的加权区域、按内容高度堆叠、显式汇聚与分支图，以及连线边界/穿越检查。[提取记录](../scripts/vendor/geometry-provenance.json)包含符号与文件摘要，[适配器](../scripts/easy_ppt/composition.py)仍使用现有生成后端；没有导入完整 deckkit。通用区域树、来源绑定、已有组件适配及页级样式见[区域组合契约](region-composition.md)，继续复用现有 Scene/原生后端。

## 优先采用的维护方向

1. **内容到形式的选择**：借鉴 slide-maker 的意图驱动方式。对于关键或效果不成立的页，在内部比较有实质区别的表达，说明为什么适合当前信息；不把“第一个装得下”当成设计结论。不增加用户逐页审批，也不要求所有简单页留下冗长候选记录。
2. **信息关系与页面构图区分**：借鉴 PPT Master 对这几层的区分。真实关系继续约束连线和空间含义，版面可以为同一关系采用不同组合；不能把 points 的四项结构直接等同为四个同权区域。
3. **页面框架与内容组合分开**：借鉴 Anthropic 对框架与逐页构图的区分，复用现有主题/后端，补必要的页面角色与区域组合。优先检查成熟原生图形组件或转换路径，减少继续堆叠整页专用模板。
4. **以实际问题页验证复用**：用同一份必要事实验证“原句→汇聚与分支”和“主方案＋辅助比较”。先核对候选上游 API/依赖，再做实际可编辑样板与回读；没有验证可编辑性或中文排版时，不把漂亮预览当成集成完成。

## 复用方式与边界

- 方法借鉴保留指向具体版本和文件的来源说明；复制代码或资源时保留适用许可、版权、来源版本及改动记录，按已有 provenance 格式维护。
- 采用现有库时优先调用其已验证接口或抽取边界清楚的组件，仅编写必要适配；不因为上游项目存在就整包执行安装器、网络服务或所有工作流。
- 上游效果与本仓库需求不一致时，记录具体差异。例如整页图像、只面向浏览器的效果，不能直接满足原生可编辑对象要求。上游“每页必须有图”等规则也不无条件推广到所有任务。
- 测量指标用于定位页面或全稿风险。引用 composition_cues 等工具前先核对其测量范围；不把研究中的相关性、分数或阈值变成本稿审美通过的证明。
- 只有现有上游无法覆盖的具体缺口，才自行增加实现；先列出查过的 API、不能直接使用的原因和最小适配范围，再用实际问题页验证。

本轮继续原样抽取 composition_cues.py 的 _load/cues，用于可选实际页图统计；默认原生风险检查与候选比较只负责可观察的尺寸和重复风险，不把上游相关性或数值变成审美通过线。隔离执行优先调用系统 Seatbelt / bubblewrap，未从零实现沙箱；控制器的冻结输入、路径适配和回执归档属于本仓库集成，见[运行边界](quality-review.md)。

## 表达流程的适配（3.6 开发）

进一步完整阅读固定版本 PPT Master 的 generate-pptx.md 与 executor-base.md，以及 slide-maker 的 form-selection.md。采用页面任务→证据/载体→完整画面→实际看图修正的创作分工，不导入其阻塞确认或另一套导出器。canvas 提供完整原生对象来源；轮廓直接使用 python-pptx 已支持的 Office 原生形状与既有 Scene/backend。默认草案只列来源。效果证据来自同材料、新上下文普通模型的整稿运行和实际逐页比较；工程测试不代替成品判断。
