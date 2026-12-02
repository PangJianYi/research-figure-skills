# `@yhyb24p/research-figure`

**Research Figure（`rfig` v3.0.0）** 的 npm 命令包装包。解析对应平台原生启动器（Linux x64 为 `@yhyb24p/research-figure-linux-x64`）并转发命令行参数、stdio（含 `rfig mcp`）与退出码（`0`/`2`/`3`/`4`/`5`/`6`）。

## 用法

```bash
npm install -g @yhyb24p/research-figure
rfig doctor
rfig presets
rfig check Fig1.pdf --journal nature --cvd-proof
rfig mcp
```

macOS、Windows 或 Python 环境直接安装 Python 包：

```bash
uv tool install research-figure-skills
```
