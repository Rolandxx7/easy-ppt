# 最小内容输入验证集

四类灵活逐页文稿及其v3内容输入，用于验证默认自动分派，无须填写recipe、relation、composition、role或坐标。所有序号是内部来源映射，不要求用户填写。

- product-intro：实际easy-ppt能力介绍，含流程、具体产物、真实风格样板选择与检查闭环。
- operating-review：经营复盘，包含明确标注的假设测试数值、指标、原生多系列图表、表格、行动汇聚及限定条件。
- technical-proposal：通用方案表达测试，含多入口、里程碑、假设性能值、真实条件选项、反馈与架构证据。
- dense-manuscript：完整段落和事实边界的较高密度稿，不强制导语。

示例的风格选择初始为 pending。实际使用先按文稿制作样板、收到视觉选择后用 `confirm_style.py` 记录，再生成全稿；预检与单页样板不要求提前确认。维护脚本使用明确标注的测试选择，不能作为真实用户授权。产品示例的samples与技术示例的architecture.png由同后端真实PPTX渲染产生，属于独立图像素材，未将最终整页扁平化。

维护验证：`python tests/validate_design_pipeline.py --output /tmp/easy-ppt-validation`。脚本自行从同源页面重建预览资产，按三种视觉语言生成完整稿、检查合同、渲染并检查缓存。
