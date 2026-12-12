#!/usr/bin/env python3

from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent
PROJECT = "src/XnaFontTextureGenerator.Desktop/XnaFontTextureGenerator.Desktop.csproj"
PROFILES_DIR = ROOT / "src/XnaFontTextureGenerator.Desktop/Properties/PublishProfiles"


def run(args: list[str]) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def get_version() -> tuple[str, str]:
    tag_proc = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    tag = tag_proc.stdout.strip() if tag_proc.returncode == 0 else "v0.0.0"
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return tag.lstrip("v"), commit


def pack_tgz(src: Path, out: Path, executables: set[str]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out, "w:gz", compresslevel=9) as tf:
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src).as_posix()
            info = tf.gettarinfo(path, arcname=rel)
            info.mode = 0o755 if path.is_dir() or rel in executables else 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            if path.is_dir():
                tf.addfile(info)
            else:
                with path.open("rb") as f:
                    tf.addfile(info, f)


def pack_zip(src: Path, out: Path, unix_attributes: bool, executables: set[str]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    include_root = src.name.lower().endswith(".app")
    base = src.parent if include_root else src
    items = ([src] if include_root else []) + sorted(src.rglob("*"))

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in items:
            rel = path.relative_to(base).as_posix()
            arcname = rel + ("/" if path.is_dir() else "")
            info = zipfile.ZipInfo.from_file(path, arcname=arcname)
            info.create_system = 3 if unix_attributes else 0
            if unix_attributes:
                mode = (
                    stat.S_IFDIR | 0o755
                    if path.is_dir()
                    else stat.S_IFREG | (0o755 if rel in executables else 0o644)
                )
                info.external_attr = mode << 16
            else:
                info.external_attr = 0

            if path.is_dir():
                zf.writestr(info, b"")
            else:
                with path.open("rb") as f, zf.open(info, "w") as dst:
                    shutil.copyfileobj(f, dst)


def main() -> None:
    prefix, suffix = get_version()

    print("\n#### Test ####\n", flush=True)
    run(["dotnet", "test", "--verbosity", "normal"])

    print("\n#### Publish ####", flush=True)
    for profile_path in sorted(PROFILES_DIR.glob("*.pubxml")):
        profile = profile_path.stem
        print(f"\n## {profile} ##\n", flush=True)

        out_dir = ROOT / "build" / profile
        run([
            "dotnet", "publish", PROJECT,
            f"-p:PublishProfile={profile}",
            f"-p:VersionPrefix={prefix}",
            f"-p:VersionSuffix={suffix}",
            "-c", "Release",
            "-o", f"build/{profile}",
            "-p:DebugType=None",
            "-p:DebugSymbols=false",
        ])

        if profile.startswith("linux-"):
            pack_tgz(out_dir, ROOT / "build" / f"xfontgen.{profile}.tar.gz", {"xfontgen"})
        elif profile.startswith("osx-"):
            app_bundle = next(out_dir.glob("*.app"))
            pack_zip(
                app_bundle,
                ROOT / "build" / f"xfontgen.{profile}.zip",
                unix_attributes=True,
                executables={f"{app_bundle.name}/Contents/MacOS/xfontgen"},
            )
        elif profile.startswith("win-"):
            pack_zip(
                out_dir,
                ROOT / "build" / f"xfontgen.{profile}.zip",
                unix_attributes=False,
                executables=set(),
            )


if __name__ == "__main__":
    main()
