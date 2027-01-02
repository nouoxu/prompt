#!/usr/bin/env python3
"""Package Prompt standalone binaries, macOS .dmg/.pkg installers, Prompt.app, and portable bundles."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]

TARGET_BINS = {
    "macos-arm64": ("prompt", "build/prompt-macos-arm64", "xush", "build/xush-macos-arm64"),
    "macos-x64": ("prompt", "build/prompt-macos-x64", "xush", "build/xush-macos-x64"),
    "linux-x64": ("prompt", "build/prompt-linux-x64", "xush", "build/xush-linux-x64"),
    "linux-arm64": ("prompt", "build/prompt-linux-arm64", "xush", "build/xush-linux-arm64"),
    "linux-riscv64": ("prompt", "build/prompt-linux-riscv64", "xush", "build/xush-linux-riscv64"),
    "linux-loongarch64": ("prompt", "build/prompt-linux-loongarch64", "xush", "build/xush-linux-loongarch64"),
    "windows-x64": ("prompt.exe", "build/prompt-windows-x64.exe", "xush.exe", "build/xush-windows-x64.exe"),
    "windows-arm64": ("prompt.exe", "build/prompt-windows-arm64.exe", "xush.exe", "build/xush-windows-arm64.exe"),
    "xuos-x64": ("prompt.xex", "build/prompt.xex", "", ""),
    "xuos-arm64": ("prompt-arm64.xex", "build/prompt-arm64.xex", "", ""),
}

TARGET_LABELS = {
    "macos-arm64": "macOS Apple Silicon (arm64)",
    "macos-x64": "macOS Intel (x86_64)",
    "linux-x64": "Linux x86_64",
    "linux-arm64": "Linux AArch64 (arm64)",
    "linux-riscv64": "Linux RISC-V 64 (riscv64)",
    "linux-loongarch64": "Linux LoongArch64 (loongarch64)",
    "windows-x64": "Windows x86_64",
    "windows-arm64": "Windows ARM64",
    "xuos-x64": "XUOS x86_64 (.xex)",
    "xuos-arm64": "XUOS AArch64 (.xex)",
}


def host_target() -> str:
    sys_map = {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}
    arch_map = {"arm64": "arm64", "ARM64": "arm64", "aarch64": "arm64", "x86_64": "x64", "AMD64": "x64"}
    s = sys_map.get(platform.system())
    a = arch_map.get(platform.machine())
    if not s or not a:
        raise SystemExit(f"Unsupported host: {platform.system()} {platform.machine()}")
    return f"{s}-{a}"


def read_prompt_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^version:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit("Unable to read `version: !ver ...` from xu.xun")
    return m.group(1)


def read_xu_version() -> str:
    text = (ROOT / "xu.xun").read_text(encoding="utf-8")
    m = re.search(r"^xu:\s*!ver\s+([^\s]+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit("Unable to read `xu: !ver ...` from xu.xun")
    return m.group(1)


def find_xu_compiler() -> str:
    env_xu = os.environ.get("XU")
    if env_xu and Path(env_xu).is_file():
        return env_xu
    local_xu = ROOT.parent / "xu" / "bin" / ("xu.exe" if platform.system() == "Windows" else "xu")
    if local_xu.is_file():
        return str(local_xu)
    which_xu = shutil.which("xu")
    if which_xu:
        return which_xu
    raise SystemExit("Xu compiler not found; set XU or add xu to PATH")


def xu_build_env() -> dict[str, str]:
    env = os.environ.copy()
    local_xu_root = ROOT.parent / "xu"
    if local_xu_root.is_dir() and "XU_ROOT" not in env:
        env["XU_ROOT"] = str(local_xu_root)
        env["XU_STDLIB_ROOT"] = str(local_xu_root / "src")
        env["XUPATH"] = str(local_xu_root / "src")
    return env


def ensure_binary(target: str, explicit_bin: Path | None, is_xush: bool) -> Path | None:
    bin_name, rel_out, xush_name, xush_rel = TARGET_BINS[target]
    if is_xush and not xush_name:
        return None
    if explicit_bin is not None:
        if not explicit_bin.is_file():
            raise SystemExit(f"Specified binary does not exist: {explicit_bin}")
        return explicit_bin
    rel = xush_rel if is_xush else rel_out
    name = xush_name if is_xush else bin_name
    out_path = ROOT / rel
    if target == host_target():
        host_bin = ROOT / "build" / name
        if host_bin.is_file():
            return host_bin
    out_path.parent.mkdir(parents=True, exist_ok=True)
    xu_bin = find_xu_compiler()
    entry = "cmd/xush/main.xu" if is_xush else "."
    extra_args: list[str] = []
    if target.startswith("windows-") and not is_xush:
        extra_args = ["--gui", "--icon", str(ROOT / "assets" / "Prompt.ico")]
    subprocess.run([xu_bin, "build", f"--target={target}", *extra_args, entry, "-o", str(out_path)], cwd=ROOT, env=xu_build_env(), check=True)
    return out_path


BUNDLE_FONTS = False


def copy_assets(dest_assets: Path, bundle_fonts: bool | None = None) -> None:
    if dest_assets.exists():
        shutil.rmtree(dest_assets)
    dest_assets.mkdir(parents=True, exist_ok=True)
    src_assets = ROOT / "assets"
    logo = src_assets / "logo.png"
    if logo.is_file():
        shutil.copy2(logo, dest_assets / "logo.png")
    use_bundle = BUNDLE_FONTS if bundle_fonts is None else bundle_fonts
    if not use_bundle:
        return
    xu_assets_root = Path(os.environ.get("XU_ASSETS_ROOT", str(ROOT.parent / "assets" if (ROOT.parent / "assets").is_dir() else ROOT.parent / "xu-assets")))
    for item in ("font.ttf", "mono.ttf", "cjk.ttf", "icons.ttf", "FONT_LICENSE.txt"):
        p = xu_assets_root / "fonts" / item
        if not p.is_file():
            p = src_assets / item
        if p.is_file():
            shutil.copy2(p, dest_assets / item)


def standalone_prompt_name(target: str) -> str:
    if target.startswith("windows-"):
        return f"prompt-{target}.exe"
    if target.startswith("xuos-"):
        return f"prompt-{target}.xex"
    return f"prompt-{target}"


def standalone_xush_name(target: str) -> str | None:
    if target.startswith("xuos-"):
        return None
    if target.startswith("windows-"):
        return f"xush-{target}.exe"
    return f"xush-{target}"


def archive_name_for_target(version: str, target: str) -> str:
    ext = "zip" if target.startswith("windows-") else "tar.gz"
    return f"prompt-{version}-{target}.{ext}"


def macos_app_archive_name(version: str, target: str) -> str:
    return f"prompt-{version}-{target}-app.tar.gz"


def macos_dmg_name(version: str, target: str) -> str:
    return f"Prompt-{version}-{target}.dmg"


def macos_pkg_name(version: str, target: str) -> str:
    return f"Prompt-{version}-{target}.pkg"


def windows_installer_name(version: str, target: str) -> str:
    return f"Prompt-{version}-{target}-setup.exe"


LINUX_ARCH_MAP = {
    "linux-x64": ("amd64", "x86_64"),
    "linux-arm64": ("arm64", "aarch64"),
    "linux-riscv64": ("riscv64", "riscv64"),
    "linux-loongarch64": ("loong64", "loongarch64"),
}


def linux_installer_name(version: str, target: str) -> str:
    return f"Prompt-{version}-{target}-setup"


def linux_deb_name(version: str, target: str) -> str:
    deb_arch, _ = LINUX_ARCH_MAP[target]
    return f"prompt_{version}_{deb_arch}.deb"


def linux_rpm_name(version: str, target: str) -> str:
    _, rpm_arch = LINUX_ARCH_MAP[target]
    return f"prompt-{version}-1.{rpm_arch}.rpm"


def verify_pe_xupack_installer(setup_exe: Path, target: str, xu_bin: str, env: dict[str, str]) -> None:
    if not setup_exe.is_file() or setup_exe.stat().st_size <= 0:
        raise SystemExit(f"Expected Windows installer not produced: {setup_exe}")
    data = setup_exe.read_bytes()
    if len(data) < 0x80 or data[:2] != b"MZ":
        raise SystemExit(f"Windows installer is not a valid PE/MZ executable: {setup_exe}")
    pe_off = int.from_bytes(data[0x3C:0x40], "little")
    if pe_off + 6 > len(data) or data[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise SystemExit(f"Invalid PE header in Windows installer: {setup_exe}")
    machine = int.from_bytes(data[pe_off + 4:pe_off + 6], "little")
    exp_machine = 0xAA64 if target == "windows-arm64" else 0x8664
    if machine != exp_machine:
        raise SystemExit(f"Unexpected PE machine {hex(machine)} for {target} (expected {hex(exp_machine)}) in {setup_exe}")
    if not data.endswith(b"XUPACK02"):
        raise SystemExit(f"Windows installer missing XUPACK02 trailer: {setup_exe}")
    res = subprocess.run(
        [xu_bin, "setup", "inspect", str(setup_exe.resolve()), "--verify", "--json"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise SystemExit(
            f"xu setup inspect --verify failed (rc={res.returncode}) for {setup_exe}:\n"
            f"{res.stdout}\n{res.stderr}"
        )
    stdout = res.stdout.strip()
    if stdout.startswith("{"):
        info = json.loads(stdout)
        verify_msg = str(info.get("verify", ""))
        if not verify_msg.startswith("OK"):
            raise SystemExit(f"xu setup inspect verification failed for {setup_exe}: {verify_msg!r}")


def build_windows_installer(
    out_dir: Path,
    target: str,
    version: str,
    stage_dir: Path,
    make_archive: bool,
    stub_path: Path | None = None,
) -> Path:
    """Pack a single-file Windows XUPACK02 installer via `xu setup pack`."""
    xu_bin = find_xu_compiler()
    env = xu_build_env()
    setup_exe = (out_dir / windows_installer_name(version, target)).resolve()
    cmd = [
        xu_bin, "setup", "pack", str((ROOT / "setup.xun").resolve()),
        "--version", version,
        "--target", target,
        "--format", "exe",
        "--source", str(stage_dir.resolve()),
        "--icon", str((ROOT / "assets" / "logo.png").resolve()),
        "--license", str((ROOT / "LICENSE").resolve()),
        "--path-dir", "",
        "--bin", "prompt.exe",
        "--bin", "xush.exe",
        "-o", str(setup_exe),
    ]
    if stub_path is not None:
        cmd.extend(["--stub", str(stub_path.resolve())])
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    verify_pe_xupack_installer(setup_exe, target, xu_bin, env)
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", setup_exe)
    print(f"PASS: Created Windows XUPACK02 installer {setup_exe.name}")
    return setup_exe


ICNS_PNG_TYPES = (
    (16, b"icp4"),
    (32, b"icp5"),
    (64, b"icp6"),
    (128, b"ic07"),
    (256, b"ic08"),
    (512, b"ic09"),
    (1024, b"ic10"),
)


ICONSET_SIZES = (
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
)


def build_icns_from_svg(svg_path: Path, icns_out: Path) -> bool:
    """Render an SVG mark to a valid Apple .icns bundle."""
    if not svg_path.is_file():
        return False
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        return False
    icns_out.parent.mkdir(parents=True, exist_ok=True)
    iconutil = shutil.which("iconutil") if platform.system() == "Darwin" else None
    if iconutil:
        with tempfile.TemporaryDirectory(prefix="xu-icns-") as tmp:
            iconset = Path(tmp) / "App.iconset"
            iconset.mkdir(parents=True, exist_ok=True)
            for name, size in ICONSET_SIZES:
                subprocess.run(
                    [rsvg, "-w", str(size), "-h", str(size), str(svg_path), "-o", str(iconset / name)],
                    check=True,
                )
            subprocess.run([iconutil, "-c", "icns", str(iconset), "-o", str(icns_out)], check=True)
        return True
    chunks = bytearray()
    with tempfile.TemporaryDirectory(prefix="xu-icns-") as tmp:
        for size, ostype in ICNS_PNG_TYPES:
            png_path = Path(tmp) / f"icon_{size}.png"
            subprocess.run(
                [rsvg, "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
                check=True,
            )
            data = png_path.read_bytes()
            chunks += ostype + struct.pack(">I", 8 + len(data)) + data
    icns_out.write_bytes(b"icns" + struct.pack(">I", 8 + len(chunks)) + bytes(chunks))
    return True


def ensure_macos_icon(dest_icns: Path) -> bool:
    """Produce Prompt.icns from SVG when rsvg-convert exists, else copy assets/Prompt.icns."""
    if build_icns_from_svg(ROOT / "site" / "assets" / "prompt_mark.svg", dest_icns):
        return True
    fallback = ROOT / "assets" / "Prompt.icns"
    if fallback.is_file():
        dest_icns.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fallback, dest_icns)
        return True
    return False


def set_pe_gui_subsystem(exe_path: Path) -> None:
    """Switch a PE32/PE32+ GUI executable from WINDOWS_CUI (3) to WINDOWS_GUI (2)."""
    buf = bytearray(exe_path.read_bytes())
    if len(buf) < 0x40 or buf[:2] != b"MZ":
        raise SystemExit(f"Not a valid PE/MZ executable: {exe_path}")
    pe_off = int.from_bytes(buf[0x3C:0x40], "little")
    if pe_off + 24 + 70 > len(buf) or buf[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise SystemExit(f"Invalid PE header in {exe_path}")
    opt_off = pe_off + 24
    magic = int.from_bytes(buf[opt_off:opt_off + 2], "little")
    if magic not in (0x10B, 0x20B):
        raise SystemExit(f"Unsupported PE optional header magic {hex(magic)} in {exe_path}")
    buf[opt_off + 64:opt_off + 68] = b"\x00\x00\x00\x00"
    buf[opt_off + 68:opt_off + 70] = (2).to_bytes(2, "little")
    exe_path.write_bytes(bytes(buf))


def file_sha256(artifact: Path) -> str:
    h = hashlib.sha256()
    with artifact.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def write_sha256_entry(sums_file: Path, artifact: Path) -> None:
    digest = file_sha256(artifact)
    entries: dict[str, str] = {}
    if sums_file.is_file():
        for line in sums_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2:
                entries[parts[1].lstrip("*")] = parts[0]
    entries[artifact.name] = digest
    lines = [f"{entries[k]}  {k}" for k in sorted(entries)]
    sums_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage_standalone_binaries(
    out_dir: Path,
    target: str,
    prompt_bin: Path,
    xush_bin: Path | None,
    record_sums: bool,
) -> list[Path]:
    sums_file = out_dir / "SHA256SUMS.txt"
    outputs: list[Path] = []
    dst_prompt = out_dir / standalone_prompt_name(target)
    shutil.copy2(prompt_bin, dst_prompt)
    if target.startswith("windows-"):
        set_pe_gui_subsystem(dst_prompt)
    elif not target.startswith("xuos-"):
        dst_prompt.chmod(0o755)
    if target.startswith("macos-") and platform.system() == "Darwin" and shutil.which("codesign"):
        subprocess.run(["codesign", "--force", "--sign", "-", str(dst_prompt)], check=True)
    outputs.append(dst_prompt)

    xname = standalone_xush_name(target)
    if xush_bin is not None and xname is not None:
        dst_xush = out_dir / xname
        shutil.copy2(xush_bin, dst_xush)
        if not target.startswith("windows-"):
            dst_xush.chmod(0o755)
        if target.startswith("macos-") and platform.system() == "Darwin" and shutil.which("codesign"):
            subprocess.run(["codesign", "--force", "--sign", "-", str(dst_xush)], check=True)
        outputs.append(dst_xush)

    if record_sums:
        for art in outputs:
            write_sha256_entry(sums_file, art)
    print(f"PASS: Staged standalone binaries: {', '.join(p.name for p in outputs)}")
    return outputs


def build_macos_app(
    out_dir: Path,
    target: str,
    version: str,
    prompt_bin: Path,
    xush_bin: Path | None,
    make_archive: bool,
    keep_app_path: Path | None,
) -> None:
    with tempfile.TemporaryDirectory(prefix="prompt-app-stage-") as tmp:
        app_dir = Path(tmp) / "Prompt.app"
        contents = app_dir / "Contents"
        macos_dir = contents / "MacOS"
        res_dir = contents / "Resources"
        macos_dir.mkdir(parents=True, exist_ok=True)
        res_dir.mkdir(parents=True, exist_ok=True)

        dst_prompt = macos_dir / "prompt"
        shutil.copy2(prompt_bin, dst_prompt)
        dst_prompt.chmod(0o755)
        if xush_bin is not None:
            dst_xush = macos_dir / "xush"
            shutil.copy2(xush_bin, dst_xush)
            dst_xush.chmod(0o755)

        copy_assets(res_dir / "assets")
        cfg_src = ROOT / "config.xun"
        if cfg_src.is_file():
            shutil.copy2(cfg_src, res_dir / "config.xun")

        dest_icns = res_dir / "Prompt.icns"
        if not ensure_macos_icon(dest_icns) or not dest_icns.is_file():
            raise SystemExit("Missing or invalid Prompt.icns for macOS app bundle")
        icns_data = dest_icns.read_bytes()
        if len(icns_data) < 8 or not icns_data.startswith(b"icns"):
            raise SystemExit("Missing or invalid Prompt.icns for macOS app bundle")
        icon_entry = "    <key>CFBundleIconFile</key>\n    <string>Prompt</string>\n"

        plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleDisplayName</key>
    <string>Prompt</string>
    <key>CFBundleExecutable</key>
    <string>prompt</string>
{icon_entry}    <key>CFBundleIdentifier</key>
    <string>org.xulang.prompt</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Prompt</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>{version}</string>
    <key>CFBundleVersion</key>
    <string>{version}</string>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
"""
        (contents / "Info.plist").write_text(plist, encoding="utf-8")
        if platform.system() == "Darwin" and shutil.which("codesign"):
            subprocess.run(["codesign", "--force", "--sign", "-", "--deep", str(app_dir)], check=True)
        print(f"PASS: Built signed Prompt.app for {target}")

        if keep_app_path is not None:
            if keep_app_path.exists():
                shutil.rmtree(keep_app_path)
            keep_app_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(app_dir, keep_app_path, symlinks=True)
            print(f"PASS: Saved local app bundle at {keep_app_path}")

        sums_file = out_dir / "SHA256SUMS.txt"
        if make_archive:
            arch = out_dir / macos_app_archive_name(version, target)
            with tarfile.open(arch, "w:gz") as tf:
                tf.add(app_dir, arcname=app_dir.name)
            write_sha256_entry(sums_file, arch)
            print(f"PASS: Created app bundle archive {arch.name}")

        if platform.system() == "Darwin" and shutil.which("hdiutil"):
            dmg_stage = Path(tmp) / "dmg"
            dmg_stage.mkdir(parents=True, exist_ok=True)
            shutil.copytree(app_dir, dmg_stage / "Prompt.app", symlinks=True)
            (dmg_stage / "Applications").symlink_to("/Applications")
            dmg_out = out_dir / macos_dmg_name(version, target)
            if dmg_out.exists():
                dmg_out.unlink()
            subprocess.run(
                [
                    "hdiutil", "create",
                    "-volname", "Prompt",
                    "-srcfolder", str(dmg_stage),
                    "-ov", "-format", "UDZO",
                    str(dmg_out),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            if make_archive:
                write_sha256_entry(sums_file, dmg_out)
            print(f"PASS: Created macOS disk image {dmg_out.name}")

        if platform.system() == "Darwin" and shutil.which("pkgbuild"):
            pkg_out = out_dir / macos_pkg_name(version, target)
            if pkg_out.exists():
                pkg_out.unlink()
            subprocess.run(
                [
                    "pkgbuild",
                    "--component", str(app_dir),
                    "--install-location", "/Applications",
                    "--identifier", "org.xulang.prompt",
                    "--version", version,
                    str(pkg_out),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            if make_archive:
                write_sha256_entry(sums_file, pkg_out)
            print(f"PASS: Created macOS installer package {pkg_out.name}")


def _write_ar_archive(out_path: Path, members: list[tuple[str, bytes]]) -> None:
    chunks = [b"!<arch>\n"]
    for name, data in members:
        header = f"{name:<16}{0:<12}{0:<6}{0:<6}{0o100644:<8o}{len(data):<10}`\n".encode("ascii")
        chunks.append(header)
        chunks.append(data)
        if len(data) % 2 == 1:
            chunks.append(b"\n")
    out_path.write_bytes(b"".join(chunks))


def _tar_gz_root_dir(src_dir: Path, skip_top: set[str] | None = None) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tf:
        for p in sorted(src_dir.rglob("*")):
            rel = p.relative_to(src_dir)
            if skip_top and rel.parts[0] in skip_top:
                continue
            arc = "./" + rel.as_posix()
            st = p.lstat()
            ti = tarfile.TarInfo(name=arc)
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "root"
            ti.mtime = 0
            if p.is_symlink():
                ti.type = tarfile.SYMTYPE
                ti.linkname = os.readlink(p)
                ti.mode = 0o777
                tf.addfile(ti)
            elif p.is_dir():
                ti.type = tarfile.DIRTYPE
                ti.mode = 0o755
                tf.addfile(ti)
            elif p.is_file():
                data = p.read_bytes()
                ti.type = tarfile.REGTYPE
                ti.size = len(data)
                ti.mode = 0o755 if (st.st_mode & 0o111) else 0o644
                tf.addfile(ti, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as gz:
        gz.write(buf.getvalue())
    return out.getvalue()


def _populate_linux_fhs(stage_dir: Path, pkg_root: Path) -> None:
    if pkg_root.exists():
        shutil.rmtree(pkg_root)
    lib_dir = pkg_root / "usr/lib/prompt"
    usr_bin = pkg_root / "usr/bin"
    apps_dir = pkg_root / "usr/share/applications"
    icon_svg_dir = pkg_root / "usr/share/icons/hicolor/scalable/apps"
    icon_png_dir = pkg_root / "usr/share/icons/hicolor/256x256/apps"
    doc_dir = pkg_root / "usr/share/doc/prompt"
    for d in (lib_dir, usr_bin, apps_dir, icon_svg_dir, icon_png_dir, doc_dir):
        d.mkdir(parents=True, exist_ok=True)
    dst_prompt = lib_dir / "prompt"
    shutil.copy2(stage_dir / "prompt", dst_prompt)
    dst_prompt.chmod(0o755)
    (usr_bin / "prompt").symlink_to("../lib/prompt/prompt")
    if (stage_dir / "xush").is_file():
        dst_xush = lib_dir / "xush"
        shutil.copy2(stage_dir / "xush", dst_xush)
        dst_xush.chmod(0o755)
        (usr_bin / "xush").symlink_to("../lib/prompt/xush")
    if (stage_dir / "assets").is_dir():
        shutil.copytree(stage_dir / "assets", lib_dir / "assets")
    if (stage_dir / "config.xun").is_file():
        shutil.copy2(stage_dir / "config.xun", lib_dir / "config.xun")
    svg = ROOT / "site/assets/prompt_mark.svg"
    if svg.is_file():
        shutil.copy2(svg, icon_svg_dir / "org.xulang.prompt.svg")
    png = ROOT / "assets/logo.png"
    if png.is_file():
        shutil.copy2(png, icon_png_dir / "org.xulang.prompt.png")
    desktop = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Prompt\n"
        "GenericName=Terminal Emulator\n"
        "Comment=Pure-Xu GPU/Framebuffer Terminal Emulator & xush Shell\n"
        "Exec=/usr/bin/prompt %U\n"
        "Icon=org.xulang.prompt\n"
        "Terminal=false\n"
        "Categories=System;TerminalEmulator;\n"
    )
    (apps_dir / "org.xulang.prompt.desktop").write_text(desktop, encoding="utf-8")
    for doc in ("LICENSE", "README.md", "README.zh-CN.md", "REFERENCES.md"):
        p = ROOT / doc
        if p.is_file():
            shutil.copy2(p, doc_dir / doc)


def build_linux_installer(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    xu_bin = find_xu_compiler()
    env = xu_build_env()
    setup_bin = (out_dir / linux_installer_name(version, target)).resolve()
    with tempfile.TemporaryDirectory(prefix="prompt-linux-setup-") as tmp:
        payload_dir = Path(tmp) / "payload"
        shutil.copytree(
            stage_dir,
            payload_dir,
            ignore=shutil.ignore_patterns("install-desktop.sh", "prompt.desktop"),
        )
        cmd = [
            xu_bin, "setup", "pack", str((ROOT / "setup.xun").resolve()),
            "--version", version,
            "--target", target,
            "--format", "bin",
            "--source", str(payload_dir.resolve()),
            "--icon", str((ROOT / "assets/logo.png").resolve()),
            "--license", str((ROOT / "LICENSE").resolve()),
            "--path-dir", "",
            "--bin", "prompt",
        ]
        if (payload_dir / "xush").is_file():
            cmd.extend(["--bin", "xush"])
        cmd.extend(["-o", str(setup_bin)])
        subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    setup_bin.chmod(0o755)
    res = subprocess.run(
        [xu_bin, "setup", "inspect", str(setup_bin), "--verify", "--json"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise SystemExit(
            f"xu setup inspect --verify failed (rc={res.returncode}) for {setup_bin}:\n"
            f"{res.stdout}\n{res.stderr}"
        )
    stdout = res.stdout.strip()
    if stdout.startswith("{"):
        info = json.loads(stdout)
        verify_msg = str(info.get("verify", ""))
        if not verify_msg.startswith("OK"):
            raise SystemExit(f"xu setup inspect verification failed for {setup_bin}: {verify_msg!r}")
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", setup_bin)
    print(f"PASS: Created Linux installer {setup_bin.name}")
    return setup_bin


def build_deb(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    deb_arch, _ = LINUX_ARCH_MAP[target]
    deb_path = out_dir / linux_deb_name(version, target)
    with tempfile.TemporaryDirectory(prefix="prompt-deb-") as tmp:
        pkg_root = Path(tmp) / "pkg"
        _populate_linux_fhs(stage_dir, pkg_root)
        total_bytes = sum(p.stat().st_size for p in pkg_root.rglob("*") if p.is_file() and not p.is_symlink())
        installed_kb = max(1, (total_bytes + 1023) // 1024)
        debian_dir = pkg_root / "DEBIAN"
        debian_dir.mkdir(parents=True, exist_ok=True)
        control = (
            "Package: prompt\n"
            f"Version: {version}\n"
            "Section: utils\n"
            "Priority: optional\n"
            f"Architecture: {deb_arch}\n"
            f"Installed-Size: {installed_kb}\n"
            "Recommends: xu-assets\n"
            "Maintainer: Xu Language Project <nouoxu@gmail.com>\n"
            "Homepage: https://prompt.xulang.org\n"
            "Description: Pure-Xu GPU Terminal Emulator & xush Shell\n"
            " Standalone native terminal emulator with VT500 state engine,\n"
            " split panes, tabs, and the integrated xush shell.\n"
        )
        (debian_dir / "control").write_text(control, encoding="utf-8")
        if shutil.which("dpkg-deb"):
            subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(pkg_root), str(deb_path)], check=True)
        else:
            ctrl_tgz = _tar_gz_root_dir(debian_dir)
            data_tgz = _tar_gz_root_dir(pkg_root, skip_top={"DEBIAN"})
            _write_ar_archive(
                deb_path,
                [
                    ("debian-binary", b"2.0\n"),
                    ("control.tar.gz", ctrl_tgz),
                    ("data.tar.gz", data_tgz),
                ],
            )
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", deb_path)
    print(f"PASS: Created Debian package {deb_path.name}")
    return deb_path


def build_rpm(out_dir: Path, target: str, version: str, stage_dir: Path, make_archive: bool) -> Path:
    if not shutil.which("rpmbuild"):
        raise SystemExit("rpmbuild not found; install rpm package first")
    _, rpm_arch = LINUX_ARCH_MAP[target]
    rpm_path = out_dir / linux_rpm_name(version, target)
    with tempfile.TemporaryDirectory(prefix="prompt-rpm-") as tmp:
        topdir = Path(tmp) / "rpmbuild"
        for sub in ("BUILD", "BUILDROOT", "RPMS", "SOURCES", "SPECS", "SRPMS"):
            (topdir / sub).mkdir(parents=True, exist_ok=True)
        pkg_root = topdir / "SOURCES/root"
        _populate_linux_fhs(stage_dir, pkg_root)
        file_lines = [
            "/" + p.relative_to(pkg_root).as_posix()
            for p in sorted(pkg_root.rglob("*"))
            if p.is_file() or p.is_symlink()
        ]
        spec_lines = [
            "%global debug_package %{nil}",
            "%define __os_install_post %{nil}",
            "%define _binaries_in_noarch_packages_terminate_build 0",
            "AutoReqProv: no",
            "Name: prompt",
            f"Version: {version}",
            "Release: 1",
            "Summary: Pure-Xu GPU Terminal Emulator & xush Shell",
            "License: MIT",
            "URL: https://prompt.xulang.org",
            "Recommends: xu-assets",
            "",
            "%description",
            "Standalone native terminal emulator with VT500 state engine,",
            "split panes, tabs, and the integrated xush shell.",
            "",
            "%install",
            f"cp -a {pkg_root}/. %{{buildroot}}/",
            "",
            "%files",
            "%dir /usr/lib/prompt",
            "%dir /usr/share/doc/prompt",
            *file_lines,
        ]
        spec_path = topdir / "SPECS/prompt.spec"
        spec_path.write_text("\n".join(spec_lines) + "\n", encoding="utf-8")
        subprocess.run(
            ["rpmbuild", "--define", f"_topdir {topdir}", "--target", f"{rpm_arch}-linux", "-bb", str(spec_path)],
            check=True,
        )
        built = sorted((topdir / "RPMS").rglob("*.rpm"))
        if not built:
            raise SystemExit("rpmbuild produced no .rpm output")
        shutil.copy2(built[0], rpm_path)
    if make_archive:
        write_sha256_entry(out_dir / "SHA256SUMS.txt", rpm_path)
    print(f"PASS: Created RPM package {rpm_path.name}")
    return rpm_path


def build_portable_dist(
    out_dir: Path,
    target: str,
    version: str,
    prompt_bin: Path,
    xush_bin: Path | None,
    make_archive: bool,
    windows_installer: bool = False,
    stub_path: Path | None = None,
    linux_installer: bool = False,
    deb: bool = False,
    rpm: bool = False,
) -> None:
    bin_name, _, xush_name, _ = TARGET_BINS[target]
    with tempfile.TemporaryDirectory(prefix="prompt-portable-stage-") as tmp:
        stage_root = Path(tmp) if make_archive else out_dir
        stage = stage_root / f"prompt-{version}-{target}"
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir(parents=True, exist_ok=True)

        dst_prompt = stage / bin_name
        shutil.copy2(prompt_bin, dst_prompt)
        if target.startswith("windows-"):
            set_pe_gui_subsystem(dst_prompt)
        elif not target.startswith("xuos-"):
            dst_prompt.chmod(0o755)
        if target.startswith("macos-") and platform.system() == "Darwin" and shutil.which("codesign"):
            subprocess.run(["codesign", "--force", "--sign", "-", str(dst_prompt)], check=True)
        if xush_bin is not None and xush_name:
            dst_xush = stage / xush_name
            shutil.copy2(xush_bin, dst_xush)
            if not target.startswith("windows-"):
                dst_xush.chmod(0o755)
            if target.startswith("macos-") and platform.system() == "Darwin" and shutil.which("codesign"):
                subprocess.run(["codesign", "--force", "--sign", "-", str(dst_xush)], check=True)

        copy_assets(stage / "assets")
        for doc in ("config.xun", "LICENSE", "README.md", "README.zh-CN.md", "REFERENCES.md"):
            p = ROOT / doc
            if p.is_file():
                shutil.copy2(p, stage / doc)
        if target.startswith("xuos-"):
            shutil.copy2(ROOT / "manifest.xun", stage / "manifest.xun")
        if target.startswith("linux-"):
            icon_src = ROOT / "site" / "assets" / "prompt_mark.svg"
            if icon_src.is_file():
                shutil.copy2(icon_src, stage / "prompt.svg")
            desktop = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Prompt\n"
                "GenericName=Terminal Emulator\n"
                "Comment=Pure-Xu GPU/Framebuffer Terminal Emulator & xush Shell\n"
                "Exec=prompt %U\n"
                "Icon=prompt\n"
                "Terminal=false\n"
                "Categories=System;TerminalEmulator;\n"
            )
            (stage / "prompt.desktop").write_text(desktop, encoding="utf-8")
            installer = """#!/bin/sh
set -eu
SRC_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
APP_DIR="$HOME/.local/opt/prompt"
BIN_DIR="$HOME/.local/bin"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APPS_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR" "$BIN_DIR" "$ICON_DIR" "$APPS_DIR"
rm -rf "$APP_DIR"/*
cp -R "$SRC_DIR"/* "$APP_DIR/"
ln -sf "$APP_DIR/prompt" "$BIN_DIR/prompt"
if [ -f "$APP_DIR/xush" ]; then
  ln -sf "$APP_DIR/xush" "$BIN_DIR/xush"
fi
if [ -f "$APP_DIR/prompt.svg" ]; then
  cp "$APP_DIR/prompt.svg" "$ICON_DIR/prompt.svg"
fi
sed "s|^Exec=.*|Exec=$APP_DIR/prompt %U|" "$APP_DIR/prompt.desktop" > "$APPS_DIR/prompt.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" || true
echo "Installed Prompt to $APP_DIR (launcher: $APPS_DIR/prompt.desktop)"
"""
            inst_path = stage / "install-desktop.sh"
            inst_path.write_text(installer, encoding="utf-8")
            inst_path.chmod(0o755)

        if make_archive:
            sums_file = out_dir / "SHA256SUMS.txt"
            if target.startswith("windows-"):
                arch = out_dir / archive_name_for_target(version, target)
                with zipfile.ZipFile(arch, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    for p in sorted(stage.rglob("*")):
                        if p.is_file():
                            zf.write(p, p.relative_to(stage_root))
            else:
                arch = out_dir / archive_name_for_target(version, target)
                with tarfile.open(arch, "w:gz") as tf:
                    tf.add(stage, arcname=stage.name)
            write_sha256_entry(sums_file, arch)
            print(f"PASS: Created portable archive {arch.name}")
        else:
            print(f"PASS: Staged portable directory at {stage}")
        if windows_installer:
            build_windows_installer(out_dir, target, version, stage, make_archive, stub_path)
        if linux_installer:
            build_linux_installer(out_dir, target, version, stage, make_archive)
        if deb:
            build_deb(out_dir, target, version, stage, make_archive)
        if rpm:
            build_rpm(out_dir, target, version, stage, make_archive)


def is_release_asset_file(path: Path) -> bool:
    name = path.name
    if name in {"SHA256SUMS.txt", "RELEASE_NOTES.md", "validation.json"}:
        return False
    if name.endswith((".tar.gz", ".zip", ".dmg", ".pkg", ".deb", ".rpm", ".exe", ".xex", "-setup")):
        return True
    return name.startswith(("prompt-", "xush-"))


def assemble_release(
    staged_dir: Path,
    out_dir: Path,
    tag: str,
    commit: str,
    receipt_path: Path | None,
    custom_notes_path: Path | None,
    expected_targets: list[str],
) -> None:
    if not staged_dir.is_dir():
        raise SystemExit(f"Staged directory does not exist: {staged_dir}")
    version = read_prompt_version()
    xu_ver = read_xu_version()
    for t in expected_targets:
        if t not in TARGET_BINS:
            raise SystemExit(f"Unknown target in --expected-targets: {t!r}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    discovered: dict[str, Path] = {}
    for p in sorted(staged_dir.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        if not is_release_asset_file(p):
            continue
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", p.name):
            raise SystemExit(f"Unsafe asset name: {p.name!r}")
        if p.stat().st_size <= 0:
            raise SystemExit(f"Empty asset file: {p}")
        if p.name in discovered:
            raise SystemExit(f"Duplicate staged asset: {p.name}")
        discovered[p.name] = p

    direct_rows: list[tuple[str, str]] = []
    bundle_rows: list[tuple[str, str]] = []
    for t in expected_targets:
        lbl = TARGET_LABELS[t]
        if t.startswith("macos-"):
            direct_rows.append((f"{lbl} Disk Image", macos_dmg_name(version, t)))
            direct_rows.append((f"{lbl} Installer Package", macos_pkg_name(version, t)))
            bundle_rows.append((f"{lbl} App Bundle", macos_app_archive_name(version, t)))
        elif t.startswith("windows-"):
            direct_rows.append((f"{lbl} Installer", windows_installer_name(version, t)))
        elif t.startswith("linux-"):
            direct_rows.append((f"{lbl} Setup Installer", linux_installer_name(version, t)))
            direct_rows.append((f"{lbl} Debian Package", linux_deb_name(version, t)))
            direct_rows.append((f"{lbl} RPM Package", linux_rpm_name(version, t)))
        direct_rows.append((f"{lbl} (`prompt`)", standalone_prompt_name(t)))
        xn = standalone_xush_name(t)
        if xn is not None:
            direct_rows.append((f"{lbl} (`xush`)", xn))
        bundle_rows.append((f"{lbl} Portable Bundle", archive_name_for_target(version, t)))

    missing = [name for _, name in (direct_rows + bundle_rows) if name not in discovered]
    if missing:
        raise SystemExit(f"Missing expected release asset(s): {', '.join(missing)}")

    asset_paths: list[Path] = []
    for name in sorted(discovered):
        dst = out_dir / name
        shutil.copy2(discovered[name], dst)
        asset_paths.append(dst)

    sums_file = out_dir / "SHA256SUMS.txt"
    sum_lines = [f"{file_sha256(p)}  {p.name}" for p in asset_paths]
    sums_file.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    notes_lines = [
        f"# Prompt {tag} (令台)",
        "",
        f"- **Prompt version**: `{version}`",
        f"- **Pinned Xu SDK**: `v{xu_ver}`",
        f"- **License**: MIT License",
        f"- **Website**: https://prompt.xulang.org",
        f"- **Source commit**: `{commit}`",
        "",
        "Standalone single-file `prompt` binaries embed `XuIcons` vector glyphs directly and automatically fall back to native OS system fonts when run without an `assets/` folder.",
        "",
    ]
    if custom_notes_path is not None and custom_notes_path.is_file():
        custom = custom_notes_path.read_text(encoding="utf-8").strip()
        if custom:
            notes_lines += ["## Highlights", "", custom, ""]

    notes_lines += [
        "## Ready-to-Run Installers & Standalone Executables (No Extraction Needed)",
        "",
        "| Platform / Binary | File | SHA-256 |",
        "| --- | --- | --- |",
    ]
    for label, name in direct_rows:
        notes_lines.append(f"| {label} | `{name}` | `{file_sha256(out_dir / name)}` |")

    notes_lines += [
        "",
        "## Full Portable Bundles (with Bundled Fonts & Docs)",
        "",
        "| Platform / Bundle | Archive | SHA-256 |",
        "| --- | --- | --- |",
    ]
    for label, name in bundle_rows:
        notes_lines.append(f"| {label} | `{name}` | `{file_sha256(out_dir / name)}` |")

    notes_lines += [
        "",
        "## Install via Homebrew (macOS / Linux)",
        "",
        "```sh",
        "brew install nouoxu/tap/prompt",
        "```",
        "",
        "## Checksum Verification",
        "",
        "```sh",
        "shasum -a 256 -c SHA256SUMS.txt   # macOS",
        "sha256sum -c SHA256SUMS.txt       # Linux",
        "```",
        "",
    ]
    notes_file = out_dir / "RELEASE_NOTES.md"
    notes_file.write_text("\n".join(notes_lines), encoding="utf-8")

    assets_meta: dict[str, dict[str, object]] = {}
    for p in sorted(out_dir.iterdir()):
        if p.name == "RELEASE_NOTES.md" or not p.is_file():
            continue
        assets_meta[p.name] = {"size": p.stat().st_size, "sha256": file_sha256(p)}

    if receipt_path is not None:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt = {
            "tag": tag,
            "version": version,
            "source_commit": commit,
            "assets": assets_meta,
        }
        receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"PASS: Assembled {len(asset_paths)} asset(s) + SHA256SUMS.txt in {out_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default="host", help="Target name or 'host'")
    parser.add_argument("--bin", type=Path, default=None, help="Path to prebuilt prompt binary (or .xex)")
    parser.add_argument("--xush-bin", type=Path, default=None, help="Path to prebuilt xush binary (hosted targets)")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "build" / "dist", help="Output distribution directory")
    parser.add_argument("--macos-app", action="store_true", help="Build Prompt.app, .dmg, .pkg, and -app.tar.gz")
    parser.add_argument("--windows-installer", action="store_true", help="Build Windows XUPACK02 setup.exe installer via xu setup pack")
    parser.add_argument("--linux-installer", action="store_true", help="Build single-file Linux XUPACK02 setup installer via xu setup pack")
    parser.add_argument("--deb", action="store_true", help="Build Linux Debian (.deb) package")
    parser.add_argument("--rpm", action="store_true", help="Build Linux RPM (.rpm) package")
    parser.add_argument("--linux-packages", action="store_true", help="Build Linux setup installer, .deb, and .rpm")
    parser.add_argument("--stub", type=Path, default=None, help="Optional explicit xu-setup stub path for --windows-installer")
    parser.add_argument("--keep-app", type=Path, default=None, help="Optional local path to preserve Prompt.app copy")
    parser.add_argument("--standalone", action="store_true", help="Stage direct standalone prompt/xush executables")
    parser.add_argument("--archive", action="store_true", help="Create portable archives, standalone binaries, and SHA256SUMS.txt")
    parser.add_argument("--assemble", action="store_true", help="Assemble staged release assets, SHA256SUMS.txt, notes, and receipt")
    parser.add_argument("--staged-dir", type=Path, default=None, help="Input directory containing staged release assets")
    parser.add_argument("--tag", default=None, help="Release tag (e.g. v0.1.0)")
    parser.add_argument("--commit", default="", help="Source commit SHA for release receipt")
    parser.add_argument("--receipt", type=Path, default=None, help="Output path for JSON validation receipt")
    parser.add_argument("--custom-notes", type=Path, default=None, help="Optional Markdown file with custom release highlights")
    parser.add_argument("--expected-targets", nargs="+", default=None, help="Target list to verify during --assemble")
    parser.add_argument("--bundle-fonts", action="store_true", help="Bundle shared fonts from assets (default: rely on shared assets install)")
    args = parser.parse_args()
    global BUNDLE_FONTS
    BUNDLE_FONTS = bool(args.bundle_fonts)

    if args.assemble:
        if args.staged_dir is None:
            raise SystemExit("--assemble requires --staged-dir")
        version = read_prompt_version()
        tag = args.tag or f"v{version}"
        expected: list[str] = []
        if args.expected_targets:
            for item in args.expected_targets:
                for tok in item.split(","):
                    tok = tok.strip()
                    if tok:
                        expected.append(tok)
        else:
            expected = list(TARGET_BINS.keys())
        assemble_release(
            staged_dir=args.staged_dir.resolve(),
            out_dir=args.out_dir.resolve(),
            tag=tag,
            commit=args.commit.strip(),
            receipt_path=args.receipt.resolve() if args.receipt else None,
            custom_notes_path=args.custom_notes.resolve() if args.custom_notes else None,
            expected_targets=expected,
        )
        return 0

    target = host_target() if args.target == "host" else args.target
    if target not in TARGET_BINS:
        raise SystemExit(f"Unknown target {target!r}; choose from {', '.join(sorted(TARGET_BINS))}")

    version = read_prompt_version()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    prompt_bin = ensure_binary(target, args.bin.resolve() if args.bin else None, False)
    assert prompt_bin is not None
    xush_bin = ensure_binary(target, args.xush_bin.resolve() if args.xush_bin else None, True)

    if args.windows_installer and not target.startswith("windows-"):
        raise SystemExit("--windows-installer requires a windows-* target")
    linux_installer = args.linux_installer or args.linux_packages
    deb = args.deb or args.linux_packages
    rpm = args.rpm or args.linux_packages
    if (linux_installer or deb or rpm) and not target.startswith("linux-"):
        raise SystemExit("--linux-installer/--deb/--rpm/--linux-packages require a linux-* target")
    if args.standalone or args.archive:
        stage_standalone_binaries(out_dir, target, prompt_bin, xush_bin, args.archive)
    build_portable_dist(
        out_dir,
        target,
        version,
        prompt_bin,
        xush_bin,
        args.archive,
        windows_installer=args.windows_installer,
        stub_path=args.stub.resolve() if args.stub else None,
        linux_installer=linux_installer,
        deb=deb,
        rpm=rpm,
    )
    if args.macos_app:
        if not target.startswith("macos-"):
            raise SystemExit("--macos-app requires a macos-* target")
        build_macos_app(out_dir, target, version, prompt_bin, xush_bin, args.archive, args.keep_app.resolve() if args.keep_app else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
