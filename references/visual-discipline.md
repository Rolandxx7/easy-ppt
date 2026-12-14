# 视觉纪律：把视觉决策固化为执行期约束

这份文档处理一类具体问题：设计说明写了「用图形、要有一致版式、突出重点」，实际画面却仍是文字卡片墙。原因是这些说明停留在描述层，模型可以绕开。视觉纪律把它们变成**声明 + 校验**的结构：模型先声明本页的载体、锚点与全稿母题，程序在写文件前核对声明是否真实落地。

视觉纪律是 opt-in：默认生成不加检查，保持「风险只提示、不签发审美」的现状；只有 `build_deck.py --strict` 或 `check_deck.py --strict` 才把下列契约升级为硬阻断。通过检查不表示画面好看，只表示这四条结构约束已经落实。

## 四项契约

### 1. 载体声明（carrier）

`design.carrier` 取 `graphic` 或 `text`，声明本页主体由什么承载。

- `graphic`：画面必须有真实原生图形对象——`path` / `icon` / `chart` / `table` / `image`，或由原生节点框（shape）加语义连线构成的示意图。footer、页码等 furniture 不算；装饰线不算。
- `text`：允许纯文字页，但 `design.visual.kind` 必须是 `text`，并在 `design.visual.basis` 写明为何文字是合适载体（例如密集参考、逐字保留、无真实关系的并列事实）。

未声明 carrier 时：正文页若主体全部是文字、且没有合法的 text basis，strict 模式判定 `carrier-text-default`。连续三页都是纯文字时判定 `carrier-flat-sequence`——换标题、换编号、换卡片数量都不改变这个判定，因为比较的是载体类型，不是几何指纹。

关键理解：canvas schema 支持 path/icon/chart 不等于生成时会用。声明 carrier 的作用，是让「该用图形」这件事成为一条会被核对的决策，而不是一句可以略过的说明。

### 2. 视觉锚点（anchor）

`design.anchor` 填画面中承担视觉重心的对象 id。strict 模式核对它是否真的成为 display 级对象：

- display 角色的文字，字号达到母题 `type_scale.display` 的 80% 以上；或
- 占正文带 18% 以上面积的原生图形；或
- 由 3 个以上节点框加连线构成的原生示意图。

编号标签（01/02/03、marker、kicker）不计入锚点，因为它们只承担导航，不承载信息重心。真实数值、核心关键词、主图才适合做锚点。未声明锚点但画面里也没有任何 display 级对象时，判定 `anchor-missing`。

字号大不等于锚点：一个 30pt 的编号是标签，一个 88pt 的真实数字才是锚点，区别在于它是否是本页要读者第一眼抓住的信息。

### 3. 全稿母题（motif）

风格不只是色板和字体，还包括可复用的版式骨架。style 块可声明 `motif`：

```json
"motif": {
  "origin": [64, 60],
  "bands": {
    "header": [0, 0, 1280, 84],
    "title": [0, 84, 1280, 165],
    "body": [64, 189, 1152, 457],
    "footer": [0, 670, 1280, 50]
  },
  "type_scale": {"display": 88, "title": 36, "body": 20, "caption": 14},
  "page_number": true,
  "header_rule": true
}
```

所有字段可省略，省略部分用默认值。母题只声明一次，全稿正文页复用：统一的正文起点、四区坐标、成体系字阶、页眉细线与页码。封面、封底、章节页可有意打破网格，不参与母题检查。

这解决「每页自己发明坐标」的问题：没有母题时，模型每页都要重新决定标题放哪、正文从哪开始、字号用多少，结果必然不一致。

### 4. strict 门禁位置

三项契约在 `compile_deck` 之后、`build()` 写 PPTX 之前核对：

```bash
python scripts/build_deck.py style.md --output out.pptx --strict
python scripts/check_deck.py out.pptx --require-full --strict
```

- 不通过时 `build_deck` 抛错，不生成文件；单页候选预览（`--pages`）豁免，以便先做样板。
- `check_deck --strict` 把同样的错误并入交付检查的 errors。
- 默认（不带 `--strict`）四项都只是 review 提示，行为与旧版完全一致。

门禁必须在生成动作中阻断才有效——事后检查只能报告问题，不能阻止已经写出的文件被交付。

## 与 design_risks 的分工

`design_risks` 的项（orphan-line、dense-region、text-wall、flat-sequence 等）是**可观察提示**，severity 固定为 review，用于「看图时该核对什么」。视觉纪律的项是**结构契约**，opt-in 后 severity 为 blocking，用于「没做到就不许写文件」。两者读的都是声明与编译期原生对象，都不判定审美，也都不从成品反推设计。

## 仍不保证什么

通过视觉纪律只能证明四件事：图形载体真实存在、锚点真实落地、母题坐标被复用、门禁在写文件前执行。它不证明关系含义正确、文字没有裁切、版面视觉平衡——这些仍须看实际渲染页面。程序不签发审美通过。
