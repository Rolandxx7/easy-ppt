# canvas：完整的原生画面来源

这条路径面向需要逐页构建画面的任务。模型提交具体可见对象，共享 Scene/backend 生成可编辑文字、Office 形状、原生路径、图片、表格、图表与连接线。PPT Master 的完整画面来源原则是方法参考；本实现继续使用现有 python-pptx 后端，不引入另一套导出器。

## 基本结构

在 style.md 的 easy-ppt-page 执行块内写 `canvas`，design 使用 `layout:authored` 和 `visual.kind:authored`。`frame:page` 是完整页面：页标题、导语由画面来源定义；内容页的页脚与页码由引擎自动生成（封面、章节、结尾页不生成，design 写 `"footer": false` 可关闭），因此作者对象不要进入底部约 40px 的页脚带，否则编译时报出具体对象。`frame:body` 可复用已有页标题和页脚，坐标相对正文区域。

所有 box 是所在区域的百分比 `[x,y,width,height]`，取值0–100。它们不是1280×720绝对像素；引擎换算坐标。字号和线宽仍用 CSS px，文字放不下时准确报错，不删字、不缩字。

以下只是接口语法，不能作为实际任务的设计方案：

```json
{
  "id":"P1",
  "canvas":{
    "frame":"page",
    "objects":[
      {"id":"heading","type":"text","box":[6,10,88,16],"ref":"P1.title","text":"样本观察","role":"title","size":44},
      {"id":"quantity","type":"text","box":[6,37,30,25],"ref":1,"text":"42","role":"display","size":100,"color":"accent"},
      {"id":"meaning","type":"text","box":[42,41,50,24],"ref":1,"text":"份实际样本，保留来源与限定。","role":"body"}
    ]
  },
  "design":{"message":"让实际样本量与其口径一起可读","layout":"authored","visual":{"kind":"authored","refs":["P1.title",1]}}
}
```

前提是来源本来就有42份样本。数据、比例、因果和例子不能为了画面编造。全文可维护在同一 style.md，不需要项目内另写生成器。

## 原生对象

对象按数组顺序绘制，先放背景，再放前景。每个对象需要唯一的小写 id，最终名称是 `P1.canvas.id`。有意义的内容用 ref/refs 绑定本页来源；装饰显式写 `decorative:true`，不能借装饰满足来源覆盖。

| type | 内容字段 | 说明 |
|---|---|---|
| text | text、role，可选 size/color/bold/align/font | role 为 display/title/lead/label/body/caption/code/kicker/footer/marker；字体缺省来自本页主题；可用 `\n` 明确分行 |
| shape | form、fill、line、width | 原生 Office 轮廓；rect/rounded/ellipse 为常用别名，chevron/right-arrow/hexagon 等也可用 |
| icon | name、color、width | 已有 Lucide 原生路径；不是截图 |
| path | paths、fill、line、width | 原生 M/L/C/Z 路径，坐标相对自身 box，取值0–100；适合自定义轮廓与示意 |
| image | path、origin | 实际素材，按比例放入 box；不是文字占位。素材由宿主按「用户素材 → 生图 → 图片检索」取得，存入主题的 `style-assets/` 后在此引用；引擎本身不找图。`origin` 必填于门禁之下：`{"kind":"user"}`、`{"kind":"generated"}` 或 `{"kind":"searched","url":"原地址"}`，可选 `note`；缺失时判定 `image-origin-missing` |
| chart | data | 原生 type/categories/series，可选 unit；单位必须实际画在文字中 |
| table | rows | 原生等长单元格；字号来自本页正文角色 |
| line | points、color、width | 装饰细线，无 box；points 是两组百分比坐标，必须声明 decorative |
| connector | from、to、arrow、color、width | 绑定本画面中两个真实对象 id，无 box；用 ref/refs 绑定真实关系，引擎计算边界端点 |

fill/line/color 可用本页 palette 角色（ink、accent、muted、panel、rule、background、on_accent）或不带 `#` 的六位 HEX。不填 fill/line 表示无填充/无轮廓；path 的线条缺省为 accent。文本 align 为 left/center/right。

text 的 role 决定默认字号与字重，显式 size 可覆盖；display/title 缺省用 display_font，其余用 font。font 可覆盖成已安装字体的真实名称，用 `python scripts/plan_deck.py --fonts` 查看本机可用的字体。装饰文字只能是 kicker/footer/marker；正文、数字和条件必须绑定来源。

```bash
python scripts/plan_deck.py --native-catalog
```

该命令给出原生类型、文字角色与 Office 轮廓枚举。轮廓名可用命令中的大写名称，也可换成小写短横线名称。它是能力索引，不是必须逐项使用的清单。

## 真实关系与叠放

连接线必须指向同一 canvas 的实际对象，不能用箭头装饰不存在的因果。需要分叉、层级或汇聚时，明确其对象和连接关系；重复的节点文字可共享来源，数值在该来源对应的所有可见对象中共同核对。

每条 connector 都需要能说明流向或关联的实际依据。多个对象共用同一个 ref 不证明它们应按顺序串联；句子顺序、几何排列也不能充当依赖依据。检查实际页图时反向读出连线含义并逐条对照来源，详见[关系复核](design-process.md#先核对关系再画连接)。程序核对端点和几何，不自动判定自然语言中的因果与先后。

文字与图片等内容对象默认不得重叠。确需将文字放在图片或另一载体上，前景对象用 `overlay_on:"背景id"` 显式声明，且必须完整位于前面已绘制的背景载体内。未声明的重叠、移动后超出载体或改变绘制层级都会被实际检查识别。遮挡与对比度最终仍要看真实页图。

满版背景可以直接用 page_style.background，或用 decorative shape/path。版面上的全部实质内容都要出现在 objects 中，不能只写在 message、Markdown 或未执行的描述里。

## 在区域中复用

compose 的组件也可用 `kind:canvas`，content 内写 objects，缺省为区域坐标。此时不写 frame:page/body，所有对象相对分配区域；组件不会再生成页级标题或页脚。

原生图表、表格、照片和自定义画面可以通过相同区域接口组合。canvas 自己拥有对象，不再同时填写组件 layout/focus/notes；从属说明直接成为画面中的真实文字对象。

## 检查和样板

输入检查会拒绝无效引用、越界、空对象、未知字段或未保留的来源数值。独立页设计检查从来源重算声明的对象边界与连接端点；回读 QA 检查实际文字、形状轮廓、路径、层级、颜色、字号和原生对象类型。

同页候选可在 directions.json 中用 canvas 覆盖完整画面。保持语义对象 id、来源、文字/数据/图片及连接含义，改变几何、轮廓、字阶和装饰；选定后完整画面写回 style.md 并绑定场景锁。实际样板流程沿用已有用户授权，不因为换输入路径增加一次确认。

canvas 增加的是可表达范围。是否选对证据、是否有主次、图形是否承担解释，以及整稿是否有节奏，仍需按 [设计流程](design-process.md) 构思并看实际页图。
