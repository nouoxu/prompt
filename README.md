# Prompt (令台)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Xu Ecosystem](https://img.shields.io/badge/Xu-Ecosystem-E11D48.svg)](https://prompt.xulang.org)

**Prompt** (`org.xulang.prompt`, Chinese brand **令台**) is a fast, clean cross-platform terminal workspace for developers and sysadmins — with multi-tab & draggable split panes, customizable translucent themes, an easy visual Settings window, and a ready-to-use interactive shell (`xush`). Website: [prompt.xulang.org](https://prompt.xulang.org).

## What It's For & Key Benefits

- **Fast, smooth daily terminal work**: Starts immediately, uses little memory, renders Chinese, Japanese, English, and box-drawing characters sharply, and reflows text cleanly when you resize windows.
- **Stay organized with tabs & splits**: Work across multiple tabs, drag split dividers to arrange panes side by side, zoom any pane (`Cmd+Shift+Enter`), pin the window on top (`Cmd+Shift+A`), broadcast typing to multiple panes (`Cmd+Shift+I`), or jump directly between past commands (`Cmd+Up` / `Cmd+Down`).
- **Ready-to-use shell out of the box (`xush`)**: Comes with a built-in interactive shell featuring live syntax highlighting, history autosuggestions, smart folder jumping (`z`), `Ctrl+R` reverse search, 70+ handy everyday commands, and safer `rm` trash protection — plus seamless support for your existing system shell (`zsh`, `bash`, PowerShell, etc.).
- **Easy visual customization (`Cmd+,`)**: Adjust window opacity, themes (8 built-in), fonts, colors, profiles, and keyboard shortcuts from a clean 5-tab Settings window, command palette (`Cmd+Shift+P`), or plain config file.
- **Safer pasting & clickable workflows**: Warns before accidentally pasting multi-line commands, lets you click links with `Cmd+Click`, copy the previous command's output (`Cmd+Shift+C`), search scrollback inline (`Cmd+F`), and review paste history in the side Toolbelt.
- **Feels native everywhere**: Launch straight from Launchpad/Dock on macOS, double-click cleanly on Windows (no extra black console popup), install on Linux or XUOS, and update safely with rollback support.

## UI Customization

Prompt supports 4 live customization channels:
- **5-Tab `#ui/widgets` Settings Modal (`Cmd+,`) & Command Palette (`Cmd+Shift+P`)**: Centered `760x548` modal built on `#ui/widgets` (`tabs`, `segmented`, `switch_control`, `slider`, `stepper`, `select_box`, `list_box`, `input`, `badge`) with 5 tabs (`General`, `Appearance`, `Profiles`, `Colors`, `Keys`) supporting default `shell` (`system` PTY `-l` / `xush`) & live pane respawn, `Option sends Esc+ | Normal`, timestamps, auto-close on exit, multi-line paste guard, draggable opacity (`10..100%`) & inactive-dim (`0..60%`) sliders, profile create/delete/edit, 8 themes, 5 core color slots & 16 ANSI swatches with live `#RRGGBB` hex editing, paginated 25-slot live keybinding chord recorder, and atomic save to `config.xun`.
- **Configuration File (`config.xun`)**: Declarative typography (`font_family` system/custom `.ttf`/`.otf`/`.ttc` paths), `background_opacity_pct`, `always_on_top`, `global_hotkey` (system-wide summon/hide hotkey, e.g. `opt+space` or `ctrl+grave`), `window_width`/`window_height`, layout density, `copy_on_select`, `shell` / `shell_args` / `startup_cwd`, `xush_prompt` / `show_welcome` / ZLE options, custom `#RRGGBB` & `custom_ansi_0..15` palette overrides, full chord `keybind_*` bindings (lossless round-trip), top-level `profile = "<name>"` activation, and `[profile.<name>]` sections (with optional `tab_bar_mode`, `background_opacity_pct`, `shell`, `startup_cwd`, `custom_accent`).
- **Live Shell & Escape Sequences**: Run `ui theme|profile|chrome|tabbar|font|font-family|cellwidth|opacity|pin|hotkey|locale|scrollbar|scrollback|osc52|paste-sanitize|blink|bell|copy-select|bold-bright|highlight|autosuggest|shell|title|bg|fg|cursor-color|selection|accent|ansi|save|reset` in `xush` (or inside `~/.xushrc` / `$XUSHRC`, whose OSC output is preserved on startup), customize prompts via `$PROMPT`/`$PS1` (`\u`, `\h`, `\w`, `\W`, `\g`, `\?`, `\$`) or `fn xush_prompt()`, or emit `OSC 1337;SetProfile=...`, `OSC 4/104`, and `OSC 10-12/110-112` from any CLI tool.
- **CLI Flags**: `--config <path.xun>`, `--shell <xush|system|/path>`, `--cwd <dir>`, `--theme <name>`, `--profile <name>`, `--chrome <full|compact|zen>`, `--font-family <name|/path.ttf>`, `--font-size <px>`, `--opacity <10..100>`, `--pin`, `--hotkey <chord|off>`, `--locale <tag>`, `--window-size <WxH>`, `--prefs`, `--updates`, `--palette`, `--toolbelt`.
- **Self-Update**: Run `prompt self-update --check`, `prompt self-update`, or `prompt self-update --rollback` (aliases: `--check-update`, `--update`, `--rollback-update`; supports `--url <mirror>`, `--version <vX.Y.Z>`, `--install-dir <dir>`, `--app-bundle`, `--json`), open **Settings → Updates** (`prompt --updates`), or run `ui update` inside `xush`. Configure `auto_check_updates` and `update_mirror` (or `PROMPT_UPDATE_MIRROR`) in `config.xun`. Updates strictly enforce HTTPS (loopback allowed for tests), verify `SHA256SUMS.txt` before extraction, validate native Mach-O/ELF/PE headers, swap binaries/`Prompt.app` + companion `xush` atomically, and preserve `.prev` rollback backups.

## Desktop App Installation & Launch

Install **Prompt (令台)** as a native desktop app — launch directly from **Launchpad / Spotlight / `/Applications` / Dock** without needing another terminal first:

- **macOS (recommended)**:
  ```bash
  brew install --cask nouoxu/tap/prompt
  ```
  Or download `Prompt-*-macos-*.dmg` / `Prompt-*-macos-*.pkg` from [GitHub Releases](https://github.com/nouoxu/prompt/releases/latest). From source: `make install-app` (installs `/Applications/Prompt.app` with `Prompt.icns`, starting in `$HOME` automatically).
- **Windows (`x64` / `arm64`)**: Download `Prompt-*-windows-*-setup.exe` (native `xu setup` / `XUPACK02` installer with Start Menu shortcut, `PATH` registration, and Add/Remove Programs uninstaller), or use portable `prompt-*-windows-*.zip` (unzip and double-click `prompt.exe`; `IMAGE_SUBSYSTEM_WINDOWS_GUI`, no extra `cmd.exe` popup; `xush.exe` remains console CLI).
- **Linux (`x64` / `arm64` / `riscv64` / `loongarch64`)**: Download `prompt-*-linux-*.tar.gz`, extract, and run `./install-desktop.sh` to install `prompt.svg` and `prompt.desktop`.
- **Optional CLI formula** (Linux / headless): `brew install nouoxu/tap/prompt`.

Full download table: [prompt.xulang.org/install/](https://prompt.xulang.org/install/).

## Build & Verification

```bash
make build              # Build host binaries: build/prompt and build/xush
make install-app        # Build & install /Applications/Prompt.app on macOS
make test               # Run VT500 + PTY + xush + ZLE + Workspace regression suites (225 assertions)
make smoke              # Run headless smoke self-test & xush pipeline check
make check              # Typecheck all 10 prompt targets + 8 xush targets
make verify-standalone  # Isolated /tmp zero-coupling 18-target verification
make xuos-x64 xuos-arm64
python3 scripts/check_layering.py
python3 scripts/check_version.py
```

## References & Acknowledgments

See [REFERENCES.md](REFERENCES.md) for the complete bibliography of terminal emulation, Unicode, POSIX, ConPTY, and RFC specifications implemented by Prompt and `xush` (with exact source module mappings).

## Contributing & Ecosystem

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Prompt is part of the official [Xu Ecosystem](https://xulang.org/ecosystem/).

## License

[MIT License](LICENSE) — Copyright (c) 2026 ripetap. Bundled fonts in `assets/` are licensed under SIL OFL 1.1 / Apache 2.0 (see [`assets/FONT_LICENSE.txt`](assets/FONT_LICENSE.txt)).
