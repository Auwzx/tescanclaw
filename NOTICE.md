# 来源、许可证与 AI 声明

## TescanClaw

© 2026 Auwzx and TescanClaw contributors。仓库自有的 Skill、图层模板、辅助脚本、安装程序、文档与测试采用 [MIT](LICENSE)。请在再分发中保留适用的版权与许可声明。

电极规则、布局偏好及人工修订来自项目作者。OpenAI Codex 参与整理、生成和修改提示词、程序、配置、测试及说明。AI 生成的走线和检查结果需要设计者结合设备、材料和工艺复核。项目由社区维护，与 Tescan、KLayout、KlayoutClaw 及 OpenAI 官方无隶属关系。

## KlayoutClaw

[caidish/KlayoutClaw](https://github.com/caidish/KlayoutClaw/tree/26d9c3d21cce7e7f5653dedd494b0d021905576b) 的下载快照为 `26d9c3d21cce7e7f5653dedd494b0d021905576b`。© 2026 caidish。随包保留 [原 MIT 许可证](vendor/KlayoutClaw/LICENSE)。

`vendor/KlayoutClaw/pymacros` 按上游 Windows 安装器的目标结构整理，包含 MCP 服务、界面、路由和评估 worker、版本控制模块及包入口。相对上游，`plugin/klayoutclaw_vc/repo.py` 沿用 Windows Git 子进程隐藏控制台窗口的本机修订。`tests/check_klayout_gui.py` 和 `skills/scripts/mcp_client.py` 来自同一快照。其余上游示例、其他客户端和研究数据不随包发布。

## Tescan EBL toolbox

`vendor/Tescan` 来自 TescanKLayout 1.1.0.1 安装包中的独立 KLayout 插件。© 2019–2021 Tescan Brno s.r.o. [包声明](vendor/Tescan/grain.xml) 标为 GPLv3，[源码头](vendor/Tescan/python/exposure.py) 允许 GPL 第 3 版或以后版本。随包附 [GPL 许可全文](vendor/Tescan/licence.txt)、可编辑的 Python 源码、宏、UI、图标及工艺配置。本插件按其原许可提供，无担保。

2026-12-17 修改了 `tech/Tescan EBL/Tescan EBL.lyt`，移除原机的绝对目录并在文件内标注修改。未分发原安装器、卸载程序、示例版图或字节码缓存。可独立将 `vendor/Tescan` 复制到 KLayout 配置的 `salt/Tescan`，重启编辑器即可加载。修改或再分发时请遵守 [GPL 第 3 版](https://opensource.org/license/gpl-3.0) 相应条款。

各组件可单独使用，根目录 MIT 许可只适用于本项目自有内容。KLayout 编辑器、Python 解释器和可选的第三方 Python 包均由使用者另行安装，各自遵循其原许可。
