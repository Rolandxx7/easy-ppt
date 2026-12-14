# 单一设计文档 style.md

新任务保留已确认的 `outline.md`，设计只维护一份 `style.md`：全局视觉语言、本稿取舍、逐页内容转译与可执行设计放在同一文件。无需再手工同步 content.json。旧 version:3 JSON 和只含全局参数的旧 style.md 仍可沿原路径使用。

style.md 中明确两层职责：全局视觉语言默认以文字推荐，由用户确认或依明确授权代选；逐页视觉设计由模型在该约束下根据内容和表达目的自主完成。默认 --text 确认不绑定代表页；可视化样板仅按用户要求启用。封面、正文、结束页及不同内容页可以有协调的变化，无需逐页审批。

## 先设计表达，再落实字段

新建完整页面先按[设计流程](design-process.md)确定读者任务和可见证据，再用[canvas](authored-pages.md)构建完整原生画面；既有关系字段与区域组件按需要复用。默认 init 只生成来源 draft，不预填 points；draft 不能渲染。

依据文稿决定观众在每页需要看清什么对象、关系或证据。以真实样例说明的能力，优先展示样例；适合阅读的解释保留文字。确认信息并不意味着原段落必须原样放进 detail。可在保留事实、数值与限定的前提下转成短标签、关系与图注，不让全部条件反复出现在多个同级栏目。

逐页说明应针对本页：第一眼的对象是什么、哪部分信息由图形承载、必要解释放哪里、为何这样分配空间。不要给所有文字页复制同一句 basis，也不把“高级、舒服、有图形”作为完成设计的依据。按全稿功能安排重点页与说明页，避免同一密度和相同视觉重量持续铺开。

主次构图放不下时，先核对本页的信息任务与上屏转译；不能认定只要换一个 layout 就能改善。若真实信息需要的组合超出现有能力，明确具体能力缺口，按 SKILL 的组件扩展流程处理，不把有用的设计默默改成等权网格。

混合载体用 [compose 区域树](region-composition.md) 安排组件；角色及页级样式控制背景、标题和页脚。明确的汇聚与分支可以使用 diagram 的节点/边组合；真实样板比较可选 focus-previews，见[内容契约](content-input.md)。这两项已有共享适配器与实际对象检查，不需要临时重写绘图代码。

## 文件结构

普通 Markdown 记录设计依据，结构化代码块提供共享引擎能执行的数据。任意自然语言不会自动变成坐标；尚未落实为实际对象的设计仍是意图，必须通过最终 PPTX 的实际渲染检验。

```markdown
# 本稿设计规范
面向现场演示，以结论和可读示例为焦点；条件作为相邻说明。

## 项目绑定
~~~easy-ppt-deck
{"version":3,"outline":"outline.md","style_selection":{"status":"pending"}}
~~~

## 全局视觉
采用开放排版；结合实际字体与最终渲染核对字形、字号和配色。
~~~easy-ppt-style
{"language":"editorial","density":"comfortable"}
~~~

## P1
本页结论位于左侧，两个依据位于右侧；必要条件与各自依据相邻。
~~~easy-ppt-page
{
  "id":"P1",
  "points":[
    {"ref":1,"label":"主要结论","detail":"必要说明"},
    {"ref":2,"label":"支持依据"},
    {"ref":3,"label":"适用条件"}
  ],
  "design":{
    "message":"结论由依据支持，并保留适用条件",
    "layout":"focus-left","focus":1,
    "visual":{"kind":"text","basis":"本页是判断与依据，文字主次足以表达，不暗示数值或先后关系"}
  }
}
~~~
```

实际文件将 `~~~` 换成三个反引号。项目绑定块只出现一次，不放 style/pages；全局参数块只出现一次；每页一个 page 块，按文稿顺序排列且 id 不重复。内容关系、来源和 design 字段沿用[内容契约](content-input.md)和[页级契约](page-design.md)。

## 生成与迁移

```bash
python scripts/plan_deck.py --init 主题/outline.md --output 主题/style.md
python scripts/plan_deck.py --catalog
python scripts/plan_deck.py 主题/style.md
python scripts/build_deck.py 主题/style.md --preflight
```

`--init` 只生成保守来源草案，design 为 pending；模型在同一文件完成设计。默认视觉参数不是用户选择。文字全局选择、逐页设计、全稿生成和检查均直接使用 style.md；确认命令更新执行块并保留正文中的设计依据。改变页面安排时明确编辑对应章节，不由确认工具覆盖已有说明。

旧项目可合并到新路径，原文件不覆盖：

```bash
python scripts/plan_deck.py --merge 主题/content.json --output 主题/merged/style.md
```

迁移会合入原全局参数和逐页数据，重新绑定相对路径，保留原选择与样板锁。旧锁的运行时校验仍生效；迁移不会把过期样板变成新确认。既有样板锁受影响时按原授权范围处理；文字确认路径不因此要求新样板。`.contract.json` 和样板锁是自动生成的验证数据，不是第二份手工设计依据。
