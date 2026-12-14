# 全局风格记录：默认文字，样板可选

交互统一遵循[三阶段交互](interaction-flow.md)：完整文稿确认后，以文字推荐并确认整套全局风格，随后模型自主完成逐页设计。默认不展示可视化样板，不生成三套候选 PPTX 或画廊。

## 记录文字方案

style.md 同时保存全局执行参数和逐页设计，见[单一设计文档](design-document.md)。用户在对话中选择可理解的视觉语言；模型负责把它落实为参数和实际对象，用户不填写 JSON。

文字描述应覆盖气质、配色角色、字体体系、图形/图片语言、密度与留白，并说明本稿适配理由。它不固定各页构图，也不承诺每页有相同的视觉载体。editorial / blueprint / signal 是兼容的实现种子，可用 overrides 和页面角色适配；不直接把这三个名字作为每次推荐的风格。

模型先将已选全局方向落实到当前 style.md 的 easy-ppt-style 块，再运行：

~~~bash
python scripts/confirm_style.py 主题/style.md --text --name "本次已选方案名称" --description "实际已选的整套视觉语言与适用约束" --evidence "实际风格阶段回复及对应方案上下文"
~~~

--text 使用当前文档的全局参数，不编译页面，不要求样板、预览、索引或代表页锁。此时其他页可以仍是来源 draft。记录包含 text-choice、名称、实际描述、真实选择依据与全局参数指纹，不修改逐页设计。

明确授权视觉代选时，在同一路径加 --delegate，真实记录授权；不要把用户选择伪装成代选，也不把“文稿可以”伪装成风格选择。

全局参数变化时，核对其是否仍在已选方案和实际授权范围内，再更新记录。授权范围内的实现校准不自动追加用户审批；拟改变整体视觉语言且未获授权时再集中确认。文件存在或命令成功不证明对话授权真实。

## 参数与单页自由

全局支持 language、density、ground、overrides、page_defaults 与 roles。常用 overrides 包括背景/正文/强调色、字体、字阶和线宽；具体字体须可用，颜色须通过对比检查。模型按本稿决定参数，不给用户技术问卷。

同一文件中的页级 canvas 或区域组件决定实际构图、主视觉和空间。全局选择不会自动重做页面对象，也不应被解释为复制某张页面的布局。文字描述本身不会自动画成图形，模型须落实对象并检查最终渲染。

~~~bash
python scripts/build_deck.py 主题/style.md --preflight
python scripts/build_deck.py 主题/style.md --output 主题/演示标题.pptx
python scripts/check_deck.py 主题/演示标题.pptx --require-full
python scripts/render_pptx_preview.py 主题/演示标题.pptx --contact-sheet
~~~

文字风格确认不替代逐页内容、来源、原生对象和成品检查；未完成的 draft 仍不能作为正式全稿。取消的是风格选择前的可视化展示，最终 PPTX 的实际渲染与看图修正继续执行。

## 用户明确要求样板时

以下为可选能力及旧项目兼容，不在默认文字流程中自动调用：

~~~bash
python scripts/make_style_samples.py 主题/style.md --page 4 --directions 主题/directions.json --output-dir 主题/candidates
python scripts/confirm_style.py 主题/style.md --index 主题/candidates/sample-index.json --option B --evidence "本轮实际样板选择及上下文"
~~~

样板必须使用真实内容和最终后端。模型自行提供需要的代表页设计，工具不会因换全局配色就重新设计构图；只有风格参数变化时，已有固定几何、字号或颜色的页面可能仍然相似。

旧 --index 路径会写回所选代表页实现并绑定该页样板锁；它不强制其他页复用该布局。自定义参考样板仍可用 --style 与 --sample 记录。旧锁保持原有一致性检查。

用户明确改用文字全局方案时，--text 解除当前输入的旧代表页绑定，保留旧样板文件；不改旧锁来冒充新实现。不得把移除旧锁后仍标为 user-choice 的旧记录当成有效迁移。

旧 --style ... --delegate 继续兼容。只有用户需要可视化样板时才阅读[预览环境](preview-runtime.md)中的样板交接；默认直接在成品阶段实际导出全稿。
