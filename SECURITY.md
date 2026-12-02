# 安全说明

如发现疑似安全问题，请通过 GitHub 仓库的 Security Advisories（`PangJianYi/research-figure-skills`）私密提交，勿在公开 Issue 附带未发表的原始数据或可识别受试者信息的影像。

工具在本地执行文件读写，MCP 服务（`rfig mcp`）仅通过 stdio 通信并只访问调用方显式传入的本地路径。
