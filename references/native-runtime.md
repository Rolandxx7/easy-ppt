> v3 新任务默认使用 [最小内容输入](content-input.md) 和 [执行风格与样板](executable-style.md)。本页保留 version:2 工程兼容；不要让新任务重复填写 recipe、relation、composition 或旧版多份记录。

# 原生生成运行时 v2

## 输入与最短路径

视觉示例：[visual-deck.json](../examples/visual-deck.json)、[按页自然组织的文稿](../examples/visual-outline.md)。基础关系回归样例仍保留。JSON 结构见 [schema](../schemas/deck.schema.json)。Python 3.9+，最小依赖 `python-pptx`、`Pillow`；完整可选依赖在 `requirements.txt`。真实预览需要已安装的 LibreOffice 和 Poppler。

```bash
python scripts/build_deck.py --source-units 主题/outline.md
python scripts/build_deck.py --list-themes
python scripts/build_deck.py 主题/deck.json --preflight
python scripts/build_deck.py 主题/deck.json --output 主题/演示标题.pptx
python scripts/check_deck.py 主题/演示标题.pptx --report 主题/check-report.json
python scripts/render_pptx_preview.py 主题/演示标题.pptx --contact-sheet
```

`deck.json` 顶层：`version:2`、`outline`（相对于 JSON 的文稿路径）、`theme`、`pages`；可选 `approved_sample`（相对 JSON 的样板锁路径）。源图路径也相对 JSON，跨平台使用 `/`。

每页：`id:"P1"`、`recipe`、`relation`，默认原样引用文稿标题与导语；可用 `title`、`lead` 提炼。内容项用 `source:["P1.body.1"]` 绑定原稿，可多对多；存在的标题/导语自动绑定；文稿没有导语时不生成导语，也不保留导语占位。标题可放在 `## P1 标题`，其余段落和列表直接作为正文来源；旧三字段稿继续兼容。`protected:["必须原样的短语"]` 必须原稿与上屏同时含完全相同的文字。空正文不产生来源单元，不写“留空”等占位话。顺序与页数必须和文稿一致。

`label` 是短标签，`detail` 是必要解释，可含 `\n`。所有非空来源单元须映射，数值须保留，映射不等于语义完整；模型仍须核对事实、限制和关系。计量单位与范围须在文案中保留，不靠机械数值集合证明正确。

## 组件接口

| recipe | relation | 内容 |
|---|---|---|
| cover | statement | 标题、导语；可选单项 `items` 作为已有汇报信息 |
| statement | statement | `items` 1–3：第一项主张，后续项简短支持 |
| parallel | parallel | `items` 2–4：开放并列区域 |
| comparison | comparison | `items` 2–5：每项 `left`、`right`、`source`，保持对应关系 |
| process | sequence | `items` 2–5：步骤及原生方向箭头 |
| feedback | cycle | 同 process，另有原生回路；`return_label` 解释反馈 |
| choice | choice | `options` 2–3，各含 `role:"option"`；`decision` 必填，`result` 可选；`inputs` 0–1 项 `role:"input"` 独立说明参考输入；可在 option 中提供 `image` 展示真实样板 |
| merge | convergence | `inputs` 2–4 项 `role:"input"` 汇入 `output` |
| routes | routes | `paths` 2–3 项 `role:"path"` 汇入 `artifact` 后进入 `check`，带返回修正回路 |
| chart | quantitative | `chart:{type:"bar/column/line", categories:[...],series:[{name,values}],source:[...]}`；真实原生可编辑图表 |
| table | matrix | `table:{rows:[[...]],source:[...]}`；最多 9 行的原生可编辑表格 |
| image_text | illustration | `image:{path,source:[...]}`，`items` 1–3；图片等比例完整放置 |

例如选择页：

```json
{"id":"P6","recipe":"choice","relation":"choice",
 "options":[
   {"role":"option","label":"方向 A","image":"samples/A.png","source":["P6.body.1"]},
   {"role":"option","label":"方向 B","image":"samples/B.png","source":["P6.body.1"]}],
 "decision":{"label":"选择、混合或修改","source":["P6.body.2"]},
 "result":{"label":"定稿 style.md","source":["P6.body.2"]},
 "inputs":[{"role":"input","label":"参考资料帮助推荐与调整","source":["P6.body.3"]}]}
```

角色约束可拒绝把 `input` 当 `option` 的结构错误，不能识别模型把错误内容故意标成 `option`；须结合文稿判断。

## 执行主题与扩展

`journal`、`drafting`、`poster` 是可运行起点，不替代内容驱动的风格选择。主题只控制字体、配色、字号、线条与封面层级，不改变关系图。可在 `theme:{id:"journal",overrides:{...}}` 中调整：`background/ink/muted/accent/panel/rule` 六位颜色、`title_px/body_px/label_px`、`cover_size_px`、`title_bold/header_rule`、`rule_px`、`font`。所有尺寸是 px（96dpi），40px 写入 PPT 为30pt；画幅1280×720。

字体按已安装候选选择，合同记录实际字体；指定不存在的字体会报错，不静默换字体。渲染器与 PowerPoint 的字体替换仍可能不同，实际看图并说明替代字体。没有自动装字体、依赖或请求密钥的代码。

预检按保守中英文宽度估算换行；溢出时报错，修改文案/组件，不缩字吞内容。几何对象可以修改，组件布局能力仍有边界；复杂版式应实现新组件或走经验证的扩展后端，不能声称支持任意设计。

## 独立合同与样板

`.contract.json` 保存生成前场景、字体与输入/运行时哈希。`check_deck.py` 从当前文稿和 JSON 独立重新编译，再回读 PPTX 对照文字、字号、位置、字体、线条、颜色、图表数值、图片和阴影继承；不从 PPTX 生成目标。合同和生成器同仓，属于回归检查，不是第三方审计。

同一个 `deck.json` 的 `--pages 4` 与全稿 P4 编译同一场景。样板选定后 `--lock-sample sample.lock.json`，再把路径写入 `approved_sample`；不同锁不允许覆盖原文件。内容、风格或实现影响该场景时失败，须出新样板并按已有授权处理。锁证明对象实现一致，不能替代对用户参考图的视觉还原检查。

修改单页后重建 PPTX 通常很快，合同列出 `changed_pages`，没有承诺 OOXML 局部拼接。预览按实际 slide XML、关系、共享资源与渲染环境缓存 PNG；共享资源变化保守刷新全稿。存在缓存未命中的页时仍做一次全稿 PDF 转换，再只栅格化需要的页；无变化不调用转换。`--pages 4,6` 可只更新相关 PNG，`--contact-sheet` 只纳入当前有效的缓存页。最终交付前应生成并看完整总览。
