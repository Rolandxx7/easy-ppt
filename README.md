# Easy PPT

**逐页打磨内容，用真实样板确定风格，再生成可编辑 PPT。**

作者：[dipdip](https://github.com/Rolandxx7) · [English](README.en.md) · [MIT](LICENSE)

![Easy PPT](assets/easy-ppt-cover.png)

用户可以只给主题，也可以提供材料、旧稿和风格参考。智能体在对话中整理完整逐页文稿，集中修改确认，再用真实正文样板选择方向，最后交付 PPTX。用户不需要编写规范或运行代码。

逐页稿按内容组织，**不强制标题、导语、正文三个字段**。开场可以是一句主张，正文可以是流程、成对信息、图表或必要解释；导语按需，信息和限定条件保持完整。

```bash
npx skills add Rolandxx7/easy-ppt
```

例如：“用 easy-ppt 帮我做一份产品介绍，我有几份材料可以参考。”已有模板、明确选择或自主决定授权时不重复确认；改法明确的局部任务直接修改。

## v3：让一般模型描述内容，程序承担重复设计

| 能力 | 实际实现 |
|---|---|
| 简化输入 | 模型写 pairs、steps、chart 等真实内容结构与来源，不写坐标或记忆组件函数 |
| 自动选用 | 程序确定关系、角色和构图，按文字测量选择分栏、网格、堆叠或纵横流程 |
| 可复用设计 | 编辑排版、技术图纸、重点海报语言，执行开源字体/色彩角色、外观和图文比例；支持品牌调整 |
| 视觉表达 | 原生流程、选择、汇聚、反馈、指标、图表、表格、证据图文，以及可编辑图标与具体产物示意 |
| 同源样板 | 同一页内容使用最终后端生成实际候选，选择后复用 style.md 和场景锁 |
| 可追溯检查 | 每项绑定原稿，保留数值与逐字短语，生成前固定预期场景，再回读实际 PPTX |
| 更新效率 | 固定组件、自动分派、精简记录、PNG缓存；内嵌Excel打包时间戳不再误触发全稿刷新 |

样板和成品使用同一原生实现，40px明确转换为30pt，形状不继承意外阴影。机械检查不能证明审美或全部语义正确，仍需查看真实总览与风险单页。

开源复用范围见 [第三方说明](THIRD_PARTY_NOTICES.md)：实际引入设计manifest、版式比例和独立小函数，以及原生矢量图标；不嵌套完整Skill或移植WorkBuddy。另有34个设计配方、12张原作者参考图用于发现方向，参考不等于已实现的任意版式能力。

## 运行与验证

Python 3.9+，默认生成依赖 python-pptx/Pillow；材料提取和旧路径的可选依赖见 [requirements.txt](requirements.txt)。真实预览另需 LibreOffice、Poppler 和可用中文字体。下列是智能体/维护命令，不要求普通用户代跑。

```bash
python scripts/plan_deck.py --init 主题/outline.md --output 主题/content.json
# 模型依据完整文稿核对关系、提炼label/detail，然后制作同页样板
python scripts/make_style_samples.py 主题/content.json --page 4 --output-dir 主题/candidates
# 按用户实际选择或已有授权引用对应style与lock
python scripts/build_deck.py 主题/content.json --output 主题/演示标题.pptx
python scripts/check_deck.py 主题/演示标题.pptx --require-full
python scripts/render_pptx_preview.py 主题/演示标题.pptx --contact-sheet
```

[内容输入](references/content-input.md) · [一般模型选用示例](references/model-playbook.md) · [执行风格与样板](references/executable-style.md) · [改造依据](references/architecture-v2.md)

完整输入实例：[产品介绍](examples/cases/product-intro/content.json)、[经营复盘](examples/cases/operating-review/content.json)、[技术方案](examples/cases/technical-proposal/content.json)、[较高密度稿](examples/cases/dense-manuscript/content.json)。数据场景明确使用假设测试值。

```bash
python -m unittest discover -s tests
node tests/test_style_gallery_client.js
python tests/validate_design_pipeline.py --output /tmp/easy-ppt-validation
```

集成验证从最小内容契约开始，覆盖4类文稿×3种执行语言，共12套完整PPT、87页及实际样板、真实渲染和变更缓存。它验证本地确定性生成及误用处理，不能冒充Hy4在WorkBuddy中的端到端表现；外部对比独立进行。

旧version:2的deck.json、HTML和布局工具继续兼容。复杂特殊版式仍需新增组件或经验证的外部后端；字体和渲染器差异以实际环境为准，没有渲染器时明确视觉未验证。
