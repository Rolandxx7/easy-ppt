# 可嵌套区域组合

当一页需要“关系图＋右侧示例和条件”或“大图＋两张辅助图”，使用 `compose`，不再为每种排列增加整页布局名。旧 `points/steps/chart` 等输入继续有效。完整可运行输入见 [示例](../examples/nested-regions/style.md)。

模型定义组件、内容、比例与阅读顺序。页面框架先测量标题、导语、边距和页脚，区域树再分配正文空间；模型不用写绝对坐标。

```json
{
  "id":"P1",
  "compose":{
    "components":{
      "main":{"kind":"diagram","content":{
        "nodes":[{"id":"a","ref":1,"label":"渠道甲"},{"id":"b","ref":1,"label":"渠道乙"},{"id":"register","ref":1,"label":"统一登记"}],
        "edges":[{"from":"a","to":"register"},{"from":"b","to":"register"}]
      }},
      "example":{"kind":"text","content":{"ref":2,"text":"实际样例与必要说明。"}},
      "notes":{"kind":"text","content":{"ref":3,"text":"适用条件。"}}
    },
    "regions":{"type":"row","weights":[6,4],"gap":28,"children":[
      {"type":"component","component":"main"},
      {"type":"column","sizing":"content","gap":24,"children":[
        {"type":"component","component":"example"},
        {"type":"component","component":"notes"}
      ]}
    ]}
  },
  "design":{"message":"先看汇聚关系，再读示例与条件","layout":"regions","visual":{"kind":"composite","refs":[1,2,3]}}
}
```

## 区域树

| 字段 | 执行方式 |
|---|---|
| `type:row` | 按 `weights` 分宽，省略时等宽 |
| `type:column` | 默认按权重分高；`sizing:content` 使用测量后的内容高度 |
| `type:component` | 用 `component` 引用一个组件 ID，不接受其他字段 |
| `gap` | 兄弟区域间距，0–120px，默认24px |
| `fit:strict` | 默认，严格执行比例；空间不足报错 |
| `fit:min-content` | 明确授权在同一容器内重新分配，先满足各区域最小需求，再按权重分剩余空间；总空间不足仍报错 |
| `align:top/center/justify` | 仅用于 `column+sizing:content`：顶部、整体居中、等距撑开；不能同时指定 weights 或 fit |

组件 ID 用小写字母开头的字母、数字、下划线或短横线。每个组件必须恰好引用一次；重复内容显式定义新实例。最多24个组件、8层容器，每个容器最多12个子区域。无跨区域业务连线；真实关系放在一个关系图组件内部。

## 组件与区域分开

组件使用 `kind/content`。`text` 的内容是有来源的文字项或数组；`image` 需要来源与实际 `path`，可带 label/detail 图注。其他 kind 为 claim、points、pairs、steps、cycle、timeline、diagram、chart、table、metrics、merge、routes、alternatives、evidence；content 沿用原同名字段的结构。不能嵌入 cover 或另一个 compose，嵌套通过区域树表达。

组件可指定 `layout`、`focus`、`notes`，沿用原关系类型的约束；cycle/routes 可通过 `feedback` 绑定真实返回说明。text/image 不接受这些字段。组件 `style` 可覆盖字体、字号及颜色；显式背景会生成本区域的原生背景对象。页标题与页脚只由页面框架绘制。所有子对象使用 `P1.components.main.*` 独立命名空间。

测量接口为 `measure(component, available_width, style)`，绘制为 `draw(component, assigned_area, style, scene)`。文字按同一字号/换行规则测量，图片按实际宽高比测量，已有原生图表和关系组件使用同一绘制函数试排测量。不会静默删字、缩字或替换布局。错误示例：`P1.body/1/1 [notes]: 可用高度 15px，当前内容需要 77px`。调整信息转译或明确比例后重新生成。

## 页级样式

全局 `easy-ppt-style` 可写 `page_defaults` 和 `roles`；页执行块可写 `role` 和 `page_style`。解析顺序为全局主题及页面默认值 → 页面角色默认值 → 本页显式设置。角色为 cover/content/section/ending；缺省 cover 页面为 cover，其余为 content。角色决定默认视觉参数，页面的内容类型仍由 payload 决定。

```json
{
  "language":"editorial",
  "page_defaults":{"margins":[44,64,66,64],"footer":true},
  "roles":{
    "cover":{"background":"142033","ink":"FFFFFF","muted":"D9DFEA","accent":"92D7FF","panel":"26374D","rule":"587084","title_px":64,"footer":false},
    "ending":{"title_px":60,"footer":false}
  }
}
```

本页 `page_style` 可覆盖背景、ink/muted/accent/panel/rule、font/display_font、title_px/body_px/label_px/lead_px/footer_px、margins、title_gap/lead_gap、footer/footer_height、title_bold/header_rule。margins 按上右下左提供四个像素数值。图文比例由区域权重表达。未安装字体、不足的对比度及无效空间报错。

解析后的 `page_style` 与分配后的 `regions` 保存在生成前场景中，原生后端、回读检查、场景锁和预览缓存共同使用。不同页面可以有不同背景、边距、标题尺度和页脚。

## 节点与关系的条件注释

普通说明用 text 区域或对应组件 notes；针对图内某一对象的条件写在 diagram 的 `annotations`：

```json
"annotations":[
  {"ref":2,"text":"仅处理已确认需求。","target":{"node":"register"}},
  {"ref":3,"text":"处理后持续跟踪。","target":{"edge":["register","status"]}}
]
```

目标必须在本图真实存在，最多4条。注释在图内的侧栏排列，图中目标与侧栏文字采用配对序号，不生成额外流程节点或因果连线。实际检查核对目标位置、注释对象和原有边。区域过窄或说明过多时报错。

## 样板、锁与检查

`directions.json` 除原有 design/style 外可写 `regions`、`role`、`page_style` 覆盖同一代表页。make_style_samples 生成实际 PPTX 并记录这些字段；confirm_style 选定后带回原 style.md，重新编译核对样板锁。内容基准不因区域和样式变化而变化，组件内容、真实关系和来源仍受约束。改变选定样板的区域、页级样式或实现会使锁失效。

生成前检查所有组件使用情况与区域空间。回读实际 PPTX 时，page_design 依据来源输入重算分区，检查组件遗漏、原生对象类型、关系图边界和对象是否越出所属区域；qa 对实际坐标、文本、字体、背景和区域再核对。不能用“仍在画布内”替代“仍在所属区域内”。场景一致性不能代替实际页图的文字识读和审美检查。

## 上游复用

分区复用固定版本 slide-maker 的原样 `columns`，内容高度堆叠复用原样 `vstack`；图边界继续使用 edge_point/_clip_segment。只增加单位转换、区域树、来源绑定和现有 Scene 的组件适配，没有引入上游自动安装器或第二套绘制后端。版本、许可、符号摘要见 [提取记录](../scripts/vendor/geometry-provenance.json)；框架与内容分离参考来源见 [上游复用](upstream-reuse.md)。
