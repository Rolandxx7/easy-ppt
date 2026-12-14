# 构图比较、风险报告与隔离验收

本页用于维护优化、统一条件的参考稿比较和需要隔离验收的任务。普通制作继续沿用默认生成、回读和看图流程；不要把维护用的隔离设置变成用户制作 PPT 的前置问卷。

## 完整制作的实际对照

流程效果需要从原始材料验证。冻结材料、任务、模型上下文条件和比较标准，分别使用两个固定 Skill 版本生成完整演示；制作端不读取参考布局或开发者预填设计。保留失败、修正、实际 PPTX 和全部页图。手写布局示例与工程测试只验证功能。

下面的工具把已完成的同主题、同页数 PPTX 统一渲染，保留每稿的 PDF、实际字体、文字、原生对象清单与文件摘要，生成逐页并排图和可放大 HTML：

```bash
python scripts/compare_decks.py --deck Old=旧版/deck.pptx --deck Reference=参考.pptx --deck New=新版/deck.pptx --materials materials.md --output-dir comparison
```

工具只汇总可观察证据，不自动评价审美。按事实完整、解释效果、识读、层级空间与全稿节奏逐页记录改善、持平、退步及取舍。独立审阅可使用匿名标签 A/B/C，只提供标准、原始材料和实际页图；不要同时给制作者理由、源目录映射或预期赢家。参考稿在当前渲染器中无法打开、字体替换、文字提取不足等限制必须保留记录，不能转成设计优劣结论。该工具不建立下述 OS 隔离边界。

## 自动兜底与显式设计

模型提供的 columns/grid/stack/focus/regions 等选择保持优先，不能因程序觉得另一种排法更好而静默替换。缺少明确构图的兼容路径会测量所有同语义可行方案，再比较估算断行、短尾行、窄栏碎句、组间高度差、空槽位及剩余高度。语言偏好只用于近似并列时排序，不再取第一个放得下的方案。

`plan_deck.py` 的 `decision.comparisons` 记录候选、可行性、比较依据和选中项。它只处理同级内容的几何选择；主次和真实关系仍由模型明确表达。比较数值不是审美评分。

## 默认风险报告

build_deck 在生成前报告可观察风险；check_deck 从实际 PPTX 读取对象、文字、字号和边界后再检查。`design_risks` 每项包含 page、code、objects、evidence。风险是需要看图的提示，不会自动删除文字、缩字、改布局或宣告审美失败。

| 风险 | 观察依据 |
|---|---|
| orphan-line / punctuation-start / fragmented-text | 实际文字和字号下估算的短尾行、行首标点、窄栏短行；最终断行以实际渲染为准 |
| repeated-text / diagram-text-repeat | 重复长文字，或说明复用多个图中标签；需人工判断重复是否有用途 |
| dense-region | 所属区域的文字量与文本框占用比例 |
| uneven-space | 正文对象按框面积加权后的重心；有意的不对称构图可以保留 |
| flat-hierarchy | 正文文字（排除标题/导语/页眉页脚后）字号接近中位数、缺少明显大字号锚点，且无图形载体；标题不计入正文尺度 |
| text-wall | 单个内容页的实质载体几乎全部是文字，且没有图表/图片/路径；纯文字确属页面任务时保留，仅作提示 |
| flat-sequence | 连续三个内容页都是文字主导且无图形载体；按载体构成判断，标题与编号变化不会掩盖它；封面/封底不计入 |
| repeated-composition | 按正文相对几何与载体类型比较连续页，区分 compose 内部排列，不把所有 regions 当作同一种构图 |

`text-wall` 与 `flat-sequence` 只描述可观察的载体构成，不判定审美。它们的作用是让「设计说明写了图形承担表达、实际画面仍是文字卡片」这种情况在生成前 preflight 与交付检查里同时显形；模型据此回到表达选择与 canvas 对象修正，不能用改 message/basis 代替改画面。

可选实际页图统计复用固定版本 slide-maker 的 `_load/cues`，包含留白、色彩、边缘密度、明暗、文字密度、色相集中与画面平衡。只报告数值，不设置“高级/漂亮”的通过线。

```bash
python -m pip install -r requirements-review.txt
python scripts/render_pptx_preview.py 项目/deck.pptx --output-dir 项目/preview --contact-sheet
python scripts/review_design.py 项目/deck.pptx --require-full --render-dir 项目/preview --report 项目/design-review.json
```

页图必须覆盖本轮最终 PPTX，文件摘要、渲染上下文和每张 PNG 缓存摘要一致；缺失或改动时拒绝将其用于统计。可选 NumPy 未安装不影响默认原生生成和检查。

## 隔离入口与信任边界

`review_gate.py` 是外部控制器。需要隔离时，由制作流程之外的操作者保管验收目录，并将制作命令交给 `produce` 启动：macOS 使用现有 Seatbelt（sandbox-exec），Linux 使用现有 bubblewrap。制作子进程只可写项目目录，不能访问验收目录；网络默认不可用。缺少后端或权限不足时直接失败，不退化为普通 subprocess。

冻结验收器另起受限进程，仅能写本轮工作目录；文稿、必要事实、参考稿、标准和检查器均只读。实际页图由冻结脚本从本轮 PPTX 重新生成。每轮提交、原始结果、错误日志和页图保留在独立目录，既有回执不覆盖。普通 check_deck 和另一名模型都不等价于这个 OS 边界。

**边界覆盖经控制器启动的进程。** 同一宿主账户上的任意外部进程仍属于可信控制端，管理员也可改变文件权限。将制作模型放在外部、同时继续给它宿主无限制写入工具，不构成整个代理已隔离；实际部署必须把制作端的写入命令都路由到该入口，或由另一 OS 账户/受控执行服务保管控制端。此 CLI 不认证人工评审身份，也不把模型填写的意见当作用户认可。

源输入和素材必须在项目内，以相对路径引用；source 是根目录的 style.md/content.json。冻结验收会归档快照，并仅规范化图片位置进行场景比较，所有内容、几何、样式和摘要仍须一致。原始文稿必须与冻结版本逐字相同；必要文字及数值再从实际 PPTX 核对。自然语言意义的等价和正确性仍需对照原始要求审阅。

### 设置固定输入

在出候选前准备原始 outline.md、统一条件的参考 PPTX，以及 requirements.json。参考稿必须先统一页数；不要在看到新稿后调整必要事实或比较标准。

```json
{
  "version":1,
  "page_count":8,
  "required_text":{
    "P1":["Easy PPT"],
    "P4":["标题页计入总页数"],
    "P7":["仅处理已确认的需求"]
  },
  "comparison":{"key_pages":[1,5,7]}
}
```

required_text 写必要短语，允许其他文字在保留事实的前提下转译。不要用模型自己生成的 scene/contract 代替原始要求。业务含义、条件是否被改变，不能只靠文字匹配自动判定。

```bash
# 验收目录位于制作代码工作区及项目目录之外，由控制端保管。
python scripts/review_gate.py seal --store /独立验收目录/本轮 --outline 项目/outline.md --requirements requirements.json --reference 统一参考稿.pptx

# 必须从控制端运行；制作命令不能读写受保护的验收目录。
python scripts/review_gate.py produce --store /独立验收目录/本轮 --project 项目 -- python /固定Skill路径/scripts/build_deck.py style.md --output deck.pptx

python /独立验收目录/本轮/runtime/scripts/review_gate.py verify --store /独立验收目录/本轮 --project 项目 --source style.md --pptx deck.pptx
```

验收与评估调用 seal 后的 runtime/scripts/review_gate.py，使本轮规则随冻结版本保留。普通正式生成仍须沿用真实视觉选择或授权；已有样板锁的项目继续核对该锁，文字确认路径无需样板锁。seal 不会替用户确认风格。`--sample` 标记技术预览，不能获得成品审美通过。`--no-render` 可排查机械问题，但不能满足最终视觉验收。

macOS 隔离进程及实际 LibreOffice 渲染已在维护验证中运行；Linux bubblewrap 启动参数有自动测试，仍需在目标 Linux 的用户命名空间权限与字体环境中验证。Windows 可使用原有宿主生成/回读，但此隔离入口需要受支持的控制端，未实现 Windows OS 隔离后端。

### 匿名比较与意见记录

验证完成后打开 `runs/<本轮ID>/comparison/index.html`。A/B 目录只提供全套实际 PNG，不附制作理由、自评分或来源映射；原始要求一并提供。参考稿和提交稿的映射另存控制端。

复制本轮 `judgement-template.json` 到控制端工作目录，在五个维度和固定关键页填写 `A`、`B` 或 `equal`，并给出具体页证据。记录命令会新建评估文件，不修改既有回执：

```bash
python /独立验收目录/本轮/runtime/scripts/review_gate.py record --store /独立验收目录/本轮 --run 本轮ID --judgement 人工评估.json
```

只有机械检查通过、完整实际页图和参考对照齐备、全部关键页不弱于参考、五个维度至少三个优于参考且其他维度不退步，并在主次或图形解释力上有改善，才记录满足固定条件。CLI 记录的是控制端提供的判断；是否来自实际人工由外部流程保证。没有判断时保持 pending-user-review，不自行补写审美通过。

## 自行验证

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
node tests/test_style_gallery_client.js
python scripts/build_deck.py examples/nested-regions/style.md --preflight
python tests/validate_design_pipeline.py --output /新的目录/跨主题回归

# 需要隔离后端及 LibreOffice/Poppler；可选页图统计另装 requirements-review.txt。
python tests/validate_review_pipeline.py --output /新的目录/隔离验收验证
```

隔离验证脚本使用明确标注的合成视觉选择和评估，检查受限生成、冻结核对、实际 A/B 页图及失败回执；它不代表用户已做审美评估。输出目录必须新建，以保留旧轮次和失败证据。
