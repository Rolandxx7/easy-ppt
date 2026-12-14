# 可执行的逐页设计

本页用于设计参数落地和实际样板制作，执行时以已确认文稿或相应免确认授权为依据。前期可参考本页判断信息主次、真实关系和图形表达；设计思考贯穿文稿组织。收集资料或文稿待确认时继续完成文稿，读取本页不表示要求用户选择风格。

模型负责每页的表达目标、主次、构图和视觉载体；共享引擎负责测量、坐标和可编辑对象。先读[审美基准](aesthetic-baseline.md)，再把判断写入 style.md 的逐页执行块 `design`；说明文字与执行选择须一致。旧 content.json 的同名字段继续兼容。用户默认只确认文稿和文字全局风格，不填写这些字段；成品由模型设计并检查。

`design` 在全局风格确认或明确代选授权后，由模型依据每页内容拟定；风格名称不决定具体构图。视觉方向默认按[文字确认流程](executable-style.md)确认，仅用户明确要求时展示样板；已有选择或授权沿用，不增加询问。

## 最小契约

```json
{
  "id":"P4",
  "points":[
    {"ref":1,"label":"主要判断","detail":"保留依据与条件"},
    {"ref":2,"label":"支持信息","detail":"解释重点"},
    {"ref":3,"label":"必要边界","detail":"避免误读"}
  ],
  "notes":[{"ref":4,"text":"适用于整页的必要提示"}],
  "design":{
    "message":"观众先理解主要判断，再读依据与边界",
    "layout":"focus-left",
    "focus":1,
    "visual":{"kind":"text","basis":"主张与支持说明适合文字层级，不添加无依据的关系"}
  }
}
```

- `message` 是本页要讲清的内容，不是“高级、简洁”等形容词。
- `layout` 是对应内容类型已实现的构图；`plan_deck.py --catalog` 返回可用项。
- `focus` 从1开始，指本页内容数组中的第几项；用于 points 的 focus-left/focus-right、steps 的 outcome、diagram 的节点，或 alternatives 的 focus-previews。outcome 的焦点为末步；diagram 的焦点可省略。
- `visual.kind` 为 text / diagram / artifacts / previews / chart / table / image / composite。
- 非文字载体须提供 `ref` 或 `refs`，绑定实际承载的本页来源。来源必须属于实际主体，不能把隐藏的设计说明当作信息保留。
- 文字表达须提供具体 `basis`。不适合图形化时保留文字；不能为了配图发明流程，也不能将明确要求图形表达的页一律改成文字例外。

真实 steps 的设计示例：`{"message":"输入经过处理，再接受检查","layout":"horizontal","visual":{"kind":"diagram","refs":[1,2,3]}}`。引擎据已选择的组件绑定实际节点、连线和空间顺序；模型不用猜 shape ID 或写坐标。类型不匹配、来源越页、缺图、构图不支持或空间不足时直接报错，不静默改选。

## 构图范围

整页自由构建可用 [canvas / authored](authored-pages.md)；以下是可复用组件，不是页面创作的唯一菜单。

| 内容 | design.layout |
|---|---|
| cover | cover-left / cover-center |
| claim | claim，主张与支持说明 |
| points | columns / grid（两列）/ stack / focus-left / focus-right / artifacts |
| steps | horizontal / vertical / outcome（2–3步）/ artifacts |
| cycle / timeline | horizontal / vertical / artifacts |
| pairs | rows |
| merge | converge-right / converge-down |
| routes | converge-check |
| alternatives | options / previews / focus-previews（放大真实选项，其余上下排列） |
| metrics / chart / table | metrics / chart / table |
| evidence | image-left / image-right |
| canvas | authored（完整可见原生画面） |
| compose | regions（[嵌套区域与组件](region-composition.md)） |
| diagram | layered-down / layered-right（显式节点与边，可同时汇聚和分支） |

`artifacts` 需要2–3项实际对象，每项指定已有 `visual` 组件；不是给所有内容套纸张容器。重点构图也支持这些对象。`previews` 要求每个候选的真实图片；`image` 对应 evidence 的实际图片；图表与表格保持原生对象。未支持的领域图形先扩展共享组件并测试，不用不相干组件冒充。

diagram 的信息关系由 nodes/edges 声明；分层顺序仅依据这些边计算，不推断业务关系。focus-previews 同样需要真实图片，focus 必填。两项复用 slide-maker 的加权区域和边界几何，经现有后端生成与回读；代码来源见[上游复用](upstream-reuse.md)。

## 样板与全稿

directions.json 每个方向可以附 `regions`、`role`、`page_style`（见[组合契约](region-composition.md)），也可以附 `design`，只覆盖同一代表页，例如同一真实 steps 比较 horizontal 与 outcome。不能只改 summary 承诺不同布局。

make_style_samples 将实际页级设计与样板锁一起记录；confirm_style 选定后把该页 design 带回原输入，重新编译核对锁。比较候选时内容基准不因 design 改变，但来源、正文和关系仍须一致；生成文件的完整输入和设计另行锁定。其他页面逐页适配同一风格，不复制代表页构图。

## 默认检查与迁移

- --init 仅生成草案，design 为 pending。预检、规划和单页试制允许未完成设计，并明确报告 pending。
- 正式 v3 全稿及 check_deck --require-full 要求每页完整 design，并检查真实视觉选择；仅已有样板锁的路径检查该锁，文字确认路径不要求样板锁。旧 v3 输入需补契约；旧 v2 项目保留兼容，不得降版本绕过新任务要求。
- 生成前检查阅读方向、焦点尺度和从属区域；生成后独立读取实际 PPTX，再检查这些关系及真实对象类型。
- 旧图形绑定、空间编码和原生图表检查已接入默认入口。开放关系图可以由节点标签与真实连线表达；装饰图标不能冒充关系图。
- 输入快照在生成前保存。设计检查依据输入契约，不以重算场景为唯一依据；设计元数据不计入上屏来源覆盖。
- design_check 只证明声明的结构是否落实；语义与审美仍须实际页图审阅。自填 message/basis 不构成验收通过，也不提供操作系统权限隔离。

不要求用户逐页审批。制作模型依据失败项改稿，不能在制作中修改检查器、降低标准或覆盖原样板来使结果过关。
