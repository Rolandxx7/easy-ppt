# 视觉纪律：把视觉决策固化为执行期约束

这份文档处理一类具体问题：设计说明写了「用图形、要有一致版式、突出重点」，实际画面却仍是文字卡片墙。原因是这些说明停留在描述层，模型可以绕开。视觉纪律把它们变成**声明 + 校验**的结构：模型先声明本页的载体、锚点与全稿母题，程序在写文件前核对声明是否真实落地。

视觉纪律门禁**默认开启**：`build_deck.py` 与 `check_deck.py` 不加任何参数就会执行，`--no-strict` 是唯一关闭方式。对照两份同题成品的结论是，只靠命令示例里写 `--strict` 时，模型重建成品会去掉该参数，检查报告对应的是旧稿，文件照常交付。现在门禁状态（enforced / preview / off）写进 contract 和 PPTX 文件的元数据，交付检查（`--require-full`）拒绝未经门禁生成的成品；检查报告记录成品的 SHA-256，成品重新生成后旧报告即失效（`check_deck.py --verify-report`）。通过检查不表示画面好看，只表示这些结构约束已经落实。

## 四项契约

### 1. 载体声明（carrier）

`design.carrier` 取 `graphic` 或 `text`，声明本页主体由什么承载。

- `graphic`：画面必须有真实原生图形对象——`path` / `chart` / `table` / `image`，或由原生节点框（shape）加语义连线构成的示意图。图标（icon）不算，不论大小；footer、页码等 furniture 不算；装饰线不算。
- `text`：允许纯文字页，但 `design.visual.kind` 必须是 `text`，并在 `design.visual.basis` 写明为何文字是合适载体（例如密集参考、逐字保留、无真实关系的并列事实）。

图形载体要达到正文尺度并承载内容才计数：

- 面积低于正文带 2% 的图形不算载体。
- 图标在任何尺寸下都不算载体。3.9.0 的稿子里，模型把单个图标放大到刚过 2% 的门槛，六个内容页就都以"一个放大图标"通过了检查，而画面承载的信息没有变化。
- 页面上没有语义连线时，面板（shape）里至少要有 16 个字的正文才算载体；只放了名称的面板不算，这种情况回到文稿补上每一项的说明。

因此「每条要点配一个图标」「一个放大图标加几段文字」「文字装进只有名称的卡片」都按文字页处理，需要补入真实图形、让容器装进内容，或声明 text 并写明 basis。

未声明 carrier 时：正文页若主体全部是文字、且没有合法的 text basis，strict 模式判定 `carrier-text-default`。连续三页都是纯文字时判定 `carrier-flat-sequence`——换标题、换编号、换卡片数量都不改变这个判定，因为比较的是载体类型，不是几何指纹。

关键理解：canvas schema 支持 path/icon/chart 不等于生成时会用。声明 carrier 的作用，是让「该用图形」这件事成为一条会被核对的决策，而不是一句可以略过的说明。

### 2. 视觉锚点（anchor）

`design.anchor` 填画面中承担视觉重心的对象 id。strict 模式核对它是否真的成为 display 级对象：

- display 角色的文字，字号达到母题 `type_scale.display` 的 80% 以上；或
- 占正文带 18% 以上面积的原生图形；或
- 由 3 个以上节点框加连线构成的原生示意图。

编号标签（01/02/03、marker、kicker）不计入锚点，因为它们只承担导航，不承载信息重心。真实数值、核心关键词、主图才适合做锚点。未声明锚点但画面里也没有任何 display 级对象时，判定 `anchor-missing`。

字号大不等于锚点：一个 30pt 的编号是标签，一个 88pt 的真实数字才是锚点，区别在于它是否是本页要读者第一眼抓住的信息。

### 4b. 字阶下限（type scale floor）

对象 `size` 可以低于 style 中的全局字阶，且此前没有任何限制；一份把 `body_px` 设为 22 的稿子里出现 18px 正文，就是这样来的。门禁核对每个正文、标签、导语和标题对象的字号不低于本稿对应角色字阶的 85%，不满足时判定 `type-undersized`。说明文字（caption）和代码没有 style 级字阶，按引擎自身的常规字阶折算：caption 不低于约 14px，code 不低于约 16px——3.10.1 的一稿里出现过 12px（9pt）的说明文字。修正方式是放大对象或重排，不是缩小文字。

### 4c. 空轮廓（empty frame）

面积不小于页面 2% 的 shape 或 path，如果里面没有任何文字或图形，判定 `frame-empty`。一个声明了来源、却被声明为有意义对象的空线框，能通过其余所有契约（它是 vector，甚至算图形载体），但在读者眼里只是一个来历不明的方框。有意为之的轮廓、色块和装饰须标 `decorative: true`。这条检查不依赖网格，封面、章节、结尾页同样执行。

标了 decorative 的大号空线框不会被阻断（封面常用线框组织标题区），但会在风险报告里以 `decorative-frame` 提示，看实际页图时核对它的构图作用。

### 4d. 配图安排（image plan）

配图由宿主负责，所以文稿必须写明要哪些图。outline.md 在某页下写 `配图：画什么`，表示这一页需要图片；全稿不配图时在首页之前写 `配图：无（原因）`。

- 文稿里没有任何配图说明：判定 `image-plan-missing`。
- 某页写了配图，画面却没有 `image` 对象：判定 `image-unfulfilled`。
- 画面上有图片对象却没有 `origin`，或 `origin.kind` 是 `searched` 而没有 `url`：判定 `image-origin-missing`。候选预览图（`option*.preview`、`preview*`）是本稿样板的渲染图，不是取来的素材，不要求 `origin`。

`origin` 写在图片对象上：`{"kind": "user"}`（用户提供的素材）、`{"kind": "generated"}`（宿主生图）或 `{"kind": "searched", "url": "原地址"}`（图片检索）；可另加 `note` 写生成方式或参考关系。输入阶段的校验与 JSON schema 同步：`kind` 不在三者之内、检索图没有网址、多出其他字段，都在读取时报错。

取图顺序固定为 **用户素材 → 生图 → 图片检索 → 原生图形**，前一步不可用才进入下一步。程序看不到宿主有没有生图或检索能力，所以 `配图：无（原因）` 仍然放行；但检查报告会为整稿无图的成品给出固定的 `images.notice`，命令行以 `IMAGE NOTICE` 打印，交付时须原话转告用户。报告的 `images.pictures` 列出每张图片的页、对象、来源类型、原网址与文件名。

`配图：` 行是给宿主的取图说明，不是上屏文字：它保存为来源单元 `P1.image`，不计入正文，也不要求出现在画面上。

### 5. 连续同构图（repeated composition）

连续三页内容页的载体几何完全相同时，读者看到的是"一页换了三个标题"。strict 模式判定 `composition-repeated`。内容确实可比（例如三个连续阶段的同类说明）时，在其中任一页的 `design.repeat_basis` 写明依据即可放行；否则回到各页任务重新决定主体与构图。

### 6. 页面家具（page furniture）

`frame:page` 的内容页会自动生成页脚与页码（与组件页一致），封面、章节、结尾页不生成；某页不需要时在 design 写 `"footer": false`。作者对象不得进入页脚区域，编译时会报出具体对象。母题的页码要求接受引擎生成的页码。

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

各契约在 `compile_deck` 之后、`build()` 写 PPTX 之前核对，默认执行：

```bash
python scripts/build_deck.py style.md --output out.pptx
python scripts/check_deck.py out.pptx --require-full --report out.check.json
python scripts/check_deck.py --verify-report out.check.json
```

- 不通过时 `build_deck` 抛错，不生成文件；单页候选预览（`--pages` 选一页）豁免，以便先做样板，但该文件的 contract 与元数据记为 `preview`，交付检查拒绝把它当成品。
- 生成时门禁状态写入 contract（`discipline`）和 PPTX 关键字（`easy-ppt-discipline enforced`）。`check_deck --require-full` 默认同时要求这两处都是 `enforced`，并重新执行全部契约。
- `--no-strict` 显式关闭：生成不阻断，contract 记为 `off`；检查命令同时加 `--no-strict` 时恢复旧行为（只输出 `design_risks` 提示）。只在用户明确只要草稿时使用。
- 检查报告记录成品文件的 SHA-256。成品重新生成后，旧报告与当前文件不一致，`--verify-report` 报告失效。

门禁必须在生成动作中阻断才有效——事后检查只能报告问题，不能阻止已经写出的文件被交付。

## 与 design_risks 的分工

`design_risks` 的项（orphan-line、dense-region、text-wall、flat-sequence、faint-container、decorative-frame 等）是**可观察提示**，severity 固定为 review，用于「看图时该核对什么」。`faint-container` 指出底色与页面背景几乎相同、又没有轮廓的容器：它们在画面上看不出来，等于文字悬空。视觉纪律的项是**结构契约**，默认为 blocking，用于「没做到就不许写文件」。两者读的都是声明与编译期原生对象，都不判定审美，也都不从成品反推设计。

## 仍不保证什么

通过视觉纪律只能证明这些事：图形载体达到正文尺度并承载内容（图标和只有名称的面板不算）、锚点真实落地、母题坐标被复用、字阶未被压低（含说明文字）、没有来历不明的空轮廓、连续页构图有意区分、文稿要求的配图确实落在画面上、每张图片都记录了来源、门禁在写文件前执行。它不证明关系含义正确、文字没有裁切、版面视觉平衡、检索图的许可确实允许本次使用——这些仍须看实际渲染页面并核对来源网址。程序不签发审美通过。
