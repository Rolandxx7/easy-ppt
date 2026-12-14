# 一般模型的内容输入契约

先确认逐页详细文稿；下面的 JSON 是模型内部工作数据，不是用户表格。新页先按[设计流程](design-process.md)选择实际证据与表达，再用 [canvas](authored-pages.md)构建完整画面，或按需要复用本页的语义组件。数据写在 style.md 的逐页执行块，见[单一设计文档](design-document.md)；旧 content.json 继续兼容。模型写内容、来源、真实关系和[页级 design](page-design.md)，程序执行实际对象并换算单位。

## 从稿件开始

默认 `--init` 的 draft 是来源清单，必须替换成实际设计。下面的语义片段是组件用法参考；需要旧的自动语义草案时显式使用 `--semantic-scaffold`。

```bash
python scripts/plan_deck.py --init 主题/outline.md --output 主题/style.md
python scripts/plan_deck.py --catalog
```

`--init` 生成保守草案，保留原稿，不自动判断因果。草拟 style 不是用户选择，style_selection 初始为 pending；按 [文字全局风格确认](executable-style.md) 用文字推荐候选并收到实际回复后，由 confirm_style.py --text 记录，再生成全稿。正文每个非空段落/条目有序号，`ref:1` 就是本页第一个来源单元；需要合并时用 `refs:[1,2]`。完整 ID 如 `P2.lead` 也可引用。标题可在 `## P1 标题`，导语按需写，普通段落无需“正文”标签。原文序号可用 `build_deck.py --source-units outline.md` 查看。

例如：

```json
{
  "version": 3,
  "outline": "outline.md",
  "style": {"language":"editorial"},
  "style_selection": {"status":"pending"},
  "pages": [
    {"id":"P1","cover":true},
    {"id":"P2","steps":[
      {"ref":1,"label":"接收材料","detail":"保留来源与条件"},
      {"ref":2,"label":"组织信息","detail":"按实际关系安排表达"},
      {"ref":3,"label":"检查交付","detail":"核对实际成品"}
    ]}
  ]
}
```

模型选择真实的内容字段，**每页只用一种**。不要同时写 steps 和 points 来“增加变化”。字段中也可直接放来源序号，如 `"steps":[1,2,3]`；代码仅在原文有短冒号标签时拆为 label/detail，不擅自改写事实。长句需要模型提炼有意义的短标签，并在 detail 保留必要说明。

## 内容字段

| 字段 | 使用条件与结构 |
|---|---|
| compose | 组件按 ID 定义，区域树引用，支持横排、竖排及内容高度堆叠；见[完整接口](region-composition.md) |
| cover | `true` 引用本页已有内容；或0–2项已有场合信息。无封面任务不使用 |
| claim | 一条主张；可加 `notes` 1–3项必要支持。不需要导语来重复主张 |
| points | 2–6项同级信息。模型选择分栏、网格或堆叠，程序测量并执行；不会加顺序箭头。可用 notes 放1–3项整页适用的补充说明，以较小字号和辅助色呈现 |
| pairs | 2–6项，每项 `ref/refs + left + right`，保持真实对应关系 |
| steps | 2–6个实际先后/依赖步骤。模型在页级 design 中选择横向、纵向或其他已支持的流程构图 |
| cycle | 2–6个实际环节；`feedback:{ref,label/detail}` 绑定返回说明与来源 |
| alternatives | `{options:[...],decision:{...},result:{...},references:[...]}`；options 2–3项真实方案，decision必填，其余可选；参考输入0–1项 |
| merge | `{inputs:[2–4项],output:{...}}`；多输入汇入同一产物 |
| routes | `{paths:[2–3项],output:{...},check:{...}}`；多路径汇入产物再检查；可用 feedback 或已有来源支持的 return_label 说明修正 |
| metrics | 1–4项 `{ref,value,unit,label,detail}`，使用真实数值、单位和口径，不造百分比；定性主张用 claim |
| chart | `{ref/refs,type,categories,series:[{name,values}],unit}`；type为bar/column/line，可加notes解读。数值和单位保留来源，图表原生可编辑 |
| table | `{ref/refs,rows:[[...]]}`，等长行，最多12行；可加一条notes口径/来源说明 |
| evidence | `{image:{ref,path},points:[1–4项]}`；使用实际图片文件和必要解读，按开源图文分栏比例绘制，不虚构素材 |
| timeline | 2–6项真实时间点/里程碑，label写实际时间，detail写该时点的事项 |
| diagram | `{nodes:[{id,ref/refs,label,detail?}],edges:[{from,to}],caption?:{ref/refs,label,detail}}`；2–12个节点、1–24条有依据的有向边，可同时表达汇聚与分支。节点 id 唯一，闭环用 cycle。节点与原文说明分别绑定来源，不自动发明关系 |

常规内容项只需 `ref/refs` 和 `label/detail`（或完整 `text`）。可选 `protected` 放在页级，保护逐字短语。页级 `title` / `lead` 可省略；没有导语时释放空间。已有标题/导语含独有信息时，显式省略前须把它绑定到正文，不能悄悄删除。

并列页的 `notes` 适合整页适用的操作提示、口径和限定条件，仍须绑定来源；不要把它们当作额外的同级栏目。仅解释某一个条目的内容继续放该项 `detail`，不能借 notes 隐藏重要事实或把主体正文缩成小字。

使用上述语义组件时，模型不用填写 recipe、relation、composition、坐标；在 design 中选择组件支持的 layout、必要的 focus、表达目标和视觉载体。canvas 则提交完整实际对象及区域内相对几何，见[原生画面来源](authored-pages.md)。--init 默认只列来源，draft 不可渲染；`--semantic-scaffold` 保留旧的语义起草方式。正式全稿要求逐页完成。最小关系片段只说明组件结构，完整设计见[契约示例](page-design.md)。程序拒绝未知字段、关系冲突、越页来源、空文字、缺失数值及无法兑现的设计。结构检查不能证明所有语义正确，仍须审阅事实与限定条件。

汇聚后还有分支时，可用 diagram 保留完整拓扑，再用 layered-down / layered-right 选择阅读方向。可选 focus 指向要强调的节点序号，caption 用于原文对照或必要图注。同一句来源可以拆成多个节点，其数字在绑定该来源的节点标签/说明中合计保留，不要求每个节点重复全部数字，也不能仅藏在 caption 中。已接入原生节点、边界连接与穿越节点检查；当前不自动绕障，直线穿过其他节点时会报错，不能隐藏真实关系。见[可执行示例](../examples/composed-diagram/style.md)。物理空间示意和任意领域插画不自动等同为节点图。

对比真实样板时，alternatives 的 options 各自提供实际 image；design 可选 focus-previews 并用 focus 指定放大的选项，其他选项上下排列。缩略图承载构图比较，文字细节仍需打开原样板；不要把预览图片称为其中每个对象都可编辑。需要逐个比较所有小字时使用完整原图，不把这个构图作为唯一比较方式。

## 按内容启用视觉，不增加用户字段

模型结合整组内容决定是否使用图标；需要时从 `plan_deck.py --catalog` 返回的 `icons` 中选名称，显式写入每项的 `icon`。省略表示不用，程序不按关键词自动补选。图标表达该项的主要对象或动作，不能因为解释中提到“截图”就把“用户选择”画成图片。同组同级条目全部指定或全部省略；部分遗漏、空名称和未知名称会阻断生成，需由模型修正。流程、选择、汇聚、反馈本身就是关系主视觉，不给所有要点强配图标。

例如一组并列说明可使用 `{"ref":1,"label":"用户确认","icon":"check-check"}` 与 `{"ref":2,"label":"规范复用","icon":"layers"}`；没有合适语义时整组省略 `icon`。名称是离线资源 ID，不要求用户选择或填写。`visual` 自带对象表达，不与 `icon` 叠加；图片本体、反馈文字、选择动作及其结果/参考说明不接受图标，候选图标放在 `options` 内。

需要展示具体产物时，可在 points/steps 的2–3个实际对象项中选 `visual`：`manuscript / style-sheet / render-plan / slide / editable-slide / claim-page / process-page / evidence-page`。只在对象确实匹配时使用；不把这些形状当成跨行业所有内容的默认插画。其他图文材料用 evidence，新的领域示意需扩展可复用组件。

## 预检与修正

```bash
python scripts/build_deck.py 主题/style.md --preflight
python scripts/plan_deck.py 主题/style.md
```

第一条检查来源、数值与空间；第二条显示程序实际选中的关系和构图。常见修正：

- “只选一种关系”：保留正确字段，不能把步骤和选项混写。
- “无效/越页来源”：按来源清单修正 ref，不生成假来源记录。
- “缺少其来源中的数值”：回到该项补回数值、单位和限定；不能借同页另一处数字蒙混过去。
- “内容超过可读空间”：先合并重复、分清短标签与解释；程序已尝试支持的同语义布局。独有信息确实装不下时按已有授权调整页面安排，不缩字、删事实或改合同。

每项实际文字必须非空，来源引用不能代替表达。图表值/类别/系列必须来自材料；自动数值检查不能发现所有变量错配，仍需检查事实含义。

完整实例：[产品介绍](../examples/cases/product-intro/content.json)、[经营复盘](../examples/cases/operating-review/content.json)、[技术方案](../examples/cases/technical-proposal/content.json)、[较高密度文稿](../examples/cases/dense-manuscript/content.json)。这些包含语义内容和逐页 design，不写坐标。数据案例均为明确标注的验证用假设值。
