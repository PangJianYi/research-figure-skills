# 基准样例说明

仓内合成样例（`examples/basic_contract/` 与 `examples/nature_multipanel/`）用于回归验证：

- 契约校验、数据源哈希与显式预处理变换记录（`dropna`、`filter`、`log10`、`log2`）
- 精确物理毫米尺寸多面板渲染（`FigureBoard` 与声明式 YAML）
- Nature、Science、Cell、PNAS、IEEE 与 generic 策略规则求值
- 原始研究图像只读哈希、显式 `um_per_px` 标定要求与非背景重复区块筛查
- 拓扑分层证据绑定 SVG 示意图（`SemanticGraph`）
- 产物检查（页面外裁切、跨行重叠、轮廓字体嵌入、色盲与灰度校验图、双向主张-数据核对）
- 本地 stdio MCP 工具/资源、多 Agent Skill 安装与投稿打包
