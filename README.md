# TescanClaw

用中文描述样品尺寸和位置，让 Codex 在 KLayout 里规划 Tescan EBL 电极、生成曝光区域，并回读 GDS、OAS 和图层配置。

[下载 Windows 配置包 ZIP](https://github.com/Auwzx/tescanclaw/archive/refs/heads/main.zip) · [设计规则与修订记录](docs/design.md) · [源码与许可证](NOTICE.md)

包内有 **TescanClaw Skill、KlayoutClaw MCP、Tescan EBL 工具箱、图层模板、安装与验证脚本**。不含 KLayout 编辑器、Python 解释器、账号信息和实验版图。核心安装从本地文件复制，无需 Git、管理员权限或额外的 Python 包。

## 在新电脑上使用

适用于 Windows x64。本项目在 KLayout 0.30.13、Python 3.11.9 上做过集成测试。

1. 准备 [KLayout 64 位编辑器](https://www.klayout.de/build.html)、[Python 3.11 x64](https://www.python.org/downloads/windows/) 和可使用本地项目的 [Codex](https://chatgpt.com/codex)。若只装了 Python Install Manager，先运行 `py install 3.11`。
2. [下载 ZIP](https://github.com/Auwzx/tescanclaw/archive/refs/heads/main.zip)，解压到长期保留的可写文件夹。进入含有 `setup.cmd` 的目录，双击 **setup.cmd**。自定义 KLayout 路径可在此目录的 PowerShell 运行下方命令。
3. 保存工作并退出占用 8765 端口的旧 KLayout 实例。双击 **check.cmd**，等到最后一行 `PASS isolated editor closed`。测试会启动独立的临时编辑器并将它关闭。
4. 双击 **launch.cmd**。保持 KLayout 编辑窗口打开，重启 Codex，在受信任的项目中新建本地聊天。以后打开本套插件都用这个启动器。

```powershell
.\setup.cmd --klayout "D:\Apps\KLayout\klayout_app.exe"
```

若命令行已有 Python 3.11 但没有 `py`，脚本会尝试 `python.exe`。也可以用指定解释器直接执行 `python -X utf8 tescanclaw.py setup`、`python -X utf8 tescanclaw.py check` 和 `python -X utf8 tescanclaw.py launch`。

## 第一条消息

先测试连接，不修改版图。

```text
请调用 klayoutclaw 的 ping 工具，确认 status 为 ok。
```

确认连接后，在自己的项目文件夹里试用。

```text
用 $tescanclaw 独立设计电极。样品 8 × 1.5 μm，中心 (0,0)，尽量布 8 路。
先检查固定标记和走线净距，完成后保存同名 GDS、OAS、LYP，报告实际测量值。
```

Skill 会根据本次输入重算，默认不读取旧版图。修改时请点名参考文件和需要保留的部分。GDS 或 OAS 重新打开时要同时加载同名 LYP。几何最终是否适合曝光需由设计者结合实际设备复核。

## 脚本和配置

| 入口 | 作用 |
| --- | --- |
| `setup.cmd` | 自动寻找编辑器，复制两套插件到本目录的 `.runtime/KLayoutHome`，配置 Skill 与本机 MCP。已有同名但内容不同的 Skill 会停下提示。 |
| `check.cmd` | 实测 MCP、临时绘图、PNG、GDS/OAS 回读、标记、双层 Origin、Exposure 属性与 LYP 显隐改色。仅在已安装可选组件时额外测试自动布线和评估。 |
| `launch.cmd` | 以编辑模式启动独立配置。只为子进程设置 KLayout 路径和回环地址，不改系统 PATH 或默认 KLayout 配置。 |
| `workers.cmd` | 可选。联网把 [固定版本的依赖](config/workers.txt) 安装到本目录的虚拟环境，用于上游 `auto_route`、`evaluate_design`。完成后重新检查并启动。这里的 `klayout` 是 Python 绑定。 |
| `py -3.11 -B tests/test_setup.py` | 不启动编辑器，检查安装、备份、重复运行、冲突保护和环境隔离。 |

- 默认装到 `%USERPROFILE%\.codex\skills\tescanclaw`，配置写入同级 Codex 主目录的 `config.toml`。设置过 `CODEX_HOME` 时使用该目录。默认用户已有 `.agents\skills\tescanclaw` 时沿用现有位置，避免重复。先备份已有配置，再按需追加 [MCP 配置段](config/klayoutclaw.toml)。冲突或格式错误时保留原文件并报错。
- 仅装 KLayout 插件可用 `.\setup.cmd --no-codex`。指定测试环境可用 `.\setup.cmd --codex-home "D:\Test\CodexHome"`，使用该环境的 Codex 也需对应设置 `CODEX_HOME`。
- 升级时将新包解压到新目录，检查本地 Skill 改动后运行 `.\setup.cmd --replace-skill`。旧 Skill 会移至原 skills 目录同级的 `tescanclaw-backups`。有需要再运行可选安装。移动目录后重新运行 setup，可选虚拟环境建议在新目录重建。
- 卸载时先关闭本套编辑器，移除此次安装的 Skill 和新增的 `[mcp_servers.klayoutclaw]` 配置段，按需还原备份，再移除下载目录。保留已有配置和自己的设计文件。

## 排查

- **找不到编辑器**　指定 `klayout_app.exe` 的绝对路径。不要选择只读版本 `klayout_vo_app.exe`。
- **端口已使用**　检查是否已开启另一套 KlayoutClaw。检查程序不会附加到正在使用的编辑器。
- **Codex 找不到工具**　确认由本包启动了 KLayout，再检查 Codex 的 MCP 设置。服务名为 `klayoutclaw`，类型为 Streamable HTTP，地址为 `http://127.0.0.1:8765/mcp`。可运行 `codex.cmd mcp get klayoutclaw`。如客户端另有配置入口，使用同一地址，避免重复注册。
- **仅有空框或颜色不对**　加载对应 LYP，展开所有层级，关闭 Cell Frames，检查 Technologic 成员源是否覆盖 `#0..1000`。

## 使用边界和许可

本机 MCP 的 `execute_script` 可以在编辑器中运行 Python。只向信任的本机客户端开放，勿转发端口。上游可能在 `.runtime` 中保存脚本、日志和临时文件，请勿分享整个已用目录。测试使用合成图形，不能替代某个样品的版图验收。原项目的显微图识别、模型与训练数据不属于这套按尺寸布线流程。

**AI 声明**　项目作者提供规则与修订意见，OpenAI Codex 参与整理、编程和测试。自有内容采用 [MIT](LICENSE)，[KlayoutClaw](https://github.com/caidish/KlayoutClaw) 保留原 MIT 许可，Tescan 工具箱按原 GPL 条款分发。版本、来源及修改见 [NOTICE](NOTICE.md)。
