# 令台 (Prompt)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Xu Ecosystem](https://img.shields.io/badge/Xu-生态-E11D48.svg)](https://prompt.xulang.org/zh/)

**令台 / Prompt**（`org.xulang.prompt`）是一款流畅顺手的跨平台命令行终端工作台 —— 支持多标签与自由分屏、半透明主题、可视化设置面板，并自带开箱即用的交互式 Shell（`xush`）。官网：[prompt.xulang.org](https://prompt.xulang.org/zh/)。

## 主要用途与优点

- **启动快、显示清晰、不卡顿**：低内存占用，高分屏下中日英文字与制表符清晰锐利，缩放窗口时文字自动平滑重排。
- **多标签与自由分屏**：支持拖拽分屏、单窗格放大（`Cmd+Shift+Enter`）、窗口置顶（`Cmd+Shift+A`）、多窗格同步输入（`Cmd+Shift+I`），并可在历史命令间快速上下跳转（`Cmd+Up` / `Cmd+Down`）。
- **开箱好用的内置 Shell（`xush`）**：自带实时语法高亮、历史自动补全建议、`z` 常用目录秒跳、`Ctrl+R` 历史搜索、70+ 常用工具命令及防误删回收站保护，也可一键切换为你习惯的系统 Shell（`zsh`、`bash`、PowerShell 等）。
- **可视化轻松定制（`Cmd+,`）**：在 5 页签设置窗口中直观调节透明度、8 套配色主题、字体、情景配置与快捷键，也可通过命令面板（`Cmd+Shift+P`）快速操作。
- **贴心细节更省心**：粘贴多行命令前自动确认防误触发，支持 `Cmd+Click` 点开链接、一键复制上一条命令输出（`Cmd+Shift+C`）、历史输出内联搜索（`Cmd+F`）以及右侧工具栏查看粘贴历史。
- **全平台原生体验**：macOS 直接从启动台/程序坞打开，Windows 双击即开不弹黑框，同时支持 Linux 与 XUOS，并内置安全自更新与回滚。

## 界面自定义体系

用户可通过以下四种方式实时定制并持久化界面外观：
- **5 页签 `#ui/widgets` 设置弹窗（`Cmd+,`）与命令面板（`Cmd+Shift+P`）**：居中 `760x548` 弹窗采用原生 `#ui/widgets` 控件（`tabs`、`segmented`、`switch_control`、`slider`、`stepper`、`select_box`、`list_box`、`input`、`badge`），包含「通用 / 外观 / 配置预设 / 配色 / 快捷键」5 个页签，支持默认 `shell`（`system` PTY `-l` / 内置 `xush`）切换与热重启、`Option 发送 Esc+ | 普通字符`、时间戳、退出自动关窗、多行粘贴确认、可拖拽不透明度（`10..100%`）与失焦变暗（`0..60%`）滑块、Profile 新建/删除/快捷编辑、8 套主题、5 核心色槽与 16 ANSI 色块及实时 `#RRGGBB` Hex 编辑、分页 25 项快捷键实时录制及原子保存。
- **配置文件（`config.xun`）**：支持 `font_family`（内置/系统字体名/自定义 `.ttf/.otf/.ttc` 路径）、`background_opacity_pct`、`always_on_top`、`global_hotkey`（系统全局唤起/隐藏快捷键，如 `opt+space`、`ctrl+grave`）、`window_width`/`window_height`、`shell` / `shell_args` / `startup_cwd`、`xush_prompt` / `show_welcome` / ZLE 配置、自定义 `#RRGGBB` 与 `custom_ansi_0..15` 调色板覆盖、完整组合键 `keybind_*`（无损双向序列化）、顶层 `profile = "<name>"` 自动激活，以及支持可选 `tab_bar_mode`、`background_opacity_pct`、`shell`、`startup_cwd`、`custom_accent` 的 `[profile.<name>]` 预设。
- **Shell 与转义序列实时联动**：在 `xush` 或 `~/.xushrc`（启动时完整保留 `ui` 等命令产生的 OSC 输出）中执行 `ui theme|profile|chrome|tabbar|font|font-family|cellwidth|opacity|pin|hotkey|locale|scrollbar|scrollback|osc52|paste-sanitize|blink|bell|copy-select|bold-bright|highlight|autosuggest|shell|title|bg|fg|cursor-color|selection|accent|ansi|save|reset`；通过 `$PROMPT`/`$PS1`（支持 `\u`/`\h`/`\w`/`\W`/`\g`/`\?`/`\$`）或 `fn xush_prompt()` 定制提示符；或由任意程序发送 `OSC 1337;SetProfile=...`、`OSC 4/104` 与 `OSC 10-12/110-112` 动态改色。
- **CLI 启动参数**：`--config <path.xun>`、`--shell <xush|system|/path>`、`--cwd <dir>`、`--theme <name>`、`--profile <name>`、`--chrome <full|compact|zen>`、`--font-family <name|/path.ttf>`、`--font-size <px>`、`--opacity <10..100>`、`--pin`、`--hotkey <chord|off>`、`--locale <tag>`、`--window-size <WxH>`、`--prefs`、`--updates`、`--palette`、`--toolbelt`。
- **在线自更新**：支持命令行 `prompt self-update --check` / `prompt self-update` / `prompt self-update --rollback`（别名 `--check-update` / `--update` / `--rollback-update`，可选 `--url <mirror>`、`--version <vX.Y.Z>`、`--install-dir <dir>`、`--app-bundle`、`--json`）、图形界面「设置 → 更新」（`prompt --updates`）及 `xush` 内置 `ui update`。可在 `config.xun` 配置 `auto_check_updates` 与 `update_mirror`（或环境变量 `PROMPT_UPDATE_MIRROR`）。更新严格强制 HTTPS、解压前校验 `SHA256SUMS.txt`、校验原生 Mach-O/ELF/PE 头、原子替换主程序/`Prompt.app` 及配套 `xush` 并保留 `.prev` 回滚备份。

## 桌面应用安装与启动

将 **Prompt（令台）** 作为原生桌面终端安装，可直接从 **启动台 / 聚焦搜索 / `/Applications` / 程序坞** 点击打开，无需先开另一个终端：

- **macOS（推荐）**：
  ```bash
  brew install --cask nouoxu/tap/prompt
  ```
  或前往 [GitHub Releases](https://github.com/nouoxu/prompt/releases/latest) 下载 `Prompt-*-macos-*.dmg` / `Prompt-*-macos-*.pkg` 双击安装。源码直装：`make install-app`（安装带 `Prompt.icns` 图标的 `/Applications/Prompt.app`，默认进入 `$HOME`）。
- **Windows（`x64` / `arm64`）**：下载 `Prompt-*-windows-*-setup.exe`（基于 `xu setup` / `XUPACK02` 的原生单文件安装向导，支持开始菜单快捷方式、加入 `PATH` 与系统卸载入口），或下载便携版 `prompt-*-windows-*.zip` 解压后双击 `prompt.exe`（`IMAGE_SUBSYSTEM_WINDOWS_GUI`，不弹出多余 `cmd.exe` 黑框；`xush.exe` 保留控制台模式）。
- **Linux（`x64` / `arm64` / `riscv64` / `loongarch64`）**：下载 `prompt-*-linux-*.tar.gz` 解压后执行 `./install-desktop.sh` 注册 `prompt.svg` 图标与 `prompt.desktop`。
- **可选 CLI 安装**（Linux / 无头环境）：`brew install nouoxu/tap/prompt`。

完整下载说明请访问 [prompt.xulang.org/zh/install/](https://prompt.xulang.org/zh/install/)。

## 构建与门禁验证

```bash
make build              # 构建宿主原生程序 build/prompt 与 build/xush
make install-app        # 构建并安装 /Applications/Prompt.app（macOS）
make test               # 运行 VT500 + PTY + xush + ZLE + 工作区全量回归测试（225 项断言）
make smoke              # 运行无头自检与 xush 管道验证
make check              # 执行 10 目标 prompt + 8 目标 xush 跨平台静态类型检查
make verify-standalone  # 在 /tmp 隔离目录验证零外部耦合 18 目标检查
make xuos-x64 xuos-arm64
python3 scripts/check_layering.py
python3 scripts/check_version.py
```

## 学术与技术标准致谢

Prompt 与 `xush` 遵循的终端模拟、Unicode、POSIX、ConPTY 与 RFC 标准文献及源码模块映射详见 [REFERENCES.md](REFERENCES.md)。

## 参与贡献与生态

欢迎提交 Issue 与 Pull Request，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。Prompt 是 [Xu 官方生态](https://xulang.org/zh/ecosystem/) 成员。

## 开源许可

代码采用 [MIT 许可证](LICENSE) 发布（Copyright (c) 2026 ripetap）；`assets/` 内置字体遵循 SIL OFL 1.1 / Apache 2.0 协议（详见 [`assets/FONT_LICENSE.txt`](assets/FONT_LICENSE.txt)）。
