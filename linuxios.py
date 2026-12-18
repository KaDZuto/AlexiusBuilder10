#!/usr/bin/env python3
"""Linux iOS IPA builder/deployer. Python 3.11+."""
import argparse
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

try:
    import tomllib
except ImportError:
    print("Python 3.11+ is required (tomllib).", file=sys.stderr)
    raise SystemExit(2)


BUILDER_ROOT = Path(__file__).resolve().parent


def bundled_sdk():
    """Return the SDK installed by scripts/setup-toolchain.sh, if present."""
    sdk = BUILDER_ROOT / "sdks" / "theos-sdks" / "iPhoneOS10.3.sdk"
    return sdk if sdk.is_dir() else None


def bundled_clang():
    """Return the bundled clang, or fall back to clang from PATH."""
    clang = BUILDER_ROOT / "toolchain" / "linux" / "iphone" / "bin" / "clang"
    return clang if clang.is_file() else Path("clang")


def load_config(path):
    p = Path(path).expanduser()
    if not p.is_file():
        return {}
    with p.open("rb") as f:
        return tomllib.load(f)


def run(cmd, cwd=None):
    print("+", shlex.join([str(x) for x in cmd]), flush=True)
    subprocess.run([str(x) for x in cmd], cwd=cwd, check=True)


def new_project(name):
    name = Path(name)
    if name.exists():
        raise SystemExit(f"Refusing to overwrite: {name}")
    template = Path(__file__).parent / "templates" / "objc"
    shutil.copytree(template, name)
    plist_path = name / "Info.plist"
    with plist_path.open("rb") as f:
        info = plistlib.load(f)
    app_name = name.name
    info["CFBundleDisplayName"] = app_name
    info["CFBundleName"] = app_name
    info["CFBundleExecutable"] = app_name
    info["CFBundleIdentifier"] = f"dev.example.{app_name.lower()}"
    with plist_path.open("wb") as f:
        plistlib.dump(info, f)
    print(f"Created project: {name}")


def resolve_build(project, args):
    config = load_config(args.config)
    b = config.get("build", {})
    sdk_value = args.sdk or os.environ.get("IOS_SDK") or b.get("sdk") or bundled_sdk()
    if not sdk_value:
        raise SystemExit(
            "Set build.sdk in config, pass --sdk, set IOS_SDK, "
            "or run scripts/setup-toolchain.sh first."
        )
    sdk = Path(sdk_value).expanduser().resolve()
    if not sdk.is_dir():
        raise SystemExit(f"SDK path is not a directory: {sdk}")
    return config, b, sdk


def build(project, args):
    project = Path(project).resolve()
    config, b, sdk = resolve_build(project, args)
    app_name = args.name or b.get("app_name") or project.name
    bundle_id = args.bundle_id or b.get("bundle_id", f"dev.example.{app_name.lower()}")
    clang = b.get("clang") or str(bundled_clang())
    target = args.target or b.get("target", "arm64-apple-ios10.0")
    plist_source = project / "Info.plist"
    sources_cfg = b.get("sources")
    if sources_cfg:
        sources = [(project / s).resolve() for s in sources_cfg]
        missing = [str(s) for s in sources if not s.is_file()]
        if missing:
            raise SystemExit("Missing source files: " + ", ".join(missing))
    else:
        sources = sorted(
            p for p in project.iterdir()
            if p.is_file() and p.suffix in (".m", ".mm")
        )
    if not sources or not plist_source.is_file():
        raise SystemExit("Project needs .m/.mm source files and Info.plist.")

    frameworks = sdk / "System" / "Library" / "Frameworks"
    if not (frameworks / "UIKit.framework").exists():
        raise SystemExit(f"UIKit.framework missing from SDK: {frameworks}")
    build_dir = project / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    app_dir = build_dir / f"{app_name}.app"
    app_dir.mkdir(parents=True)

    executable = app_dir / app_name

    # Check for native Live2D support in project
    extra_sources = []
    extra_cflags = []
    extra_ldflags = []
    live2d_dir = project / "live2d_native"
    if live2d_dir.is_dir():
        extra_cflags.extend(["-DL2D_TARGET_IPHONE=1"])
        include_dir = live2d_dir / "include"
        for d in [include_dir] + [x for x in include_dir.glob("**/*") if x.is_dir()]:
            extra_cflags.append(f"-I{d}")
        extra_cflags.append(f"-I{live2d_dir}")
        extra_cflags.append(f"-I{project}")

        lib_dir = live2d_dir / "lib"
        if lib_dir.is_dir():
            extra_ldflags.extend([f"-L{lib_dir}", "-lLive2D"])

        framework_dir = live2d_dir / "framework"
        if framework_dir.is_dir():
            for cpp in ["L2DPhysics.cpp", "L2DExpressionMotion.cpp", "L2DEyeBlink.cpp"]:
                f_path = framework_dir / cpp
                if f_path.is_file():
                    extra_sources.append(str(f_path))

    needs_cpp = live2d_dir.is_dir() or any(
        s.suffix in (".mm", ".cpp", ".cc", ".cxx") for s in sources
    )
    if needs_cpp and "clang++" not in clang:
        clang_pp = Path(clang).with_name("clang++")
        if clang_pp.is_file():
            clang = str(clang_pp)
        elif Path(clang).name == "clang":
            clang_pp = shutil.which("clang++")
            if clang_pp:
                clang = clang_pp

    command = [
        clang, "-target", target, "-isysroot", str(sdk),
        "-fobjc-arc", "-fblocks", "-O2", "-g",
    ] + [str(s) for s in sources] + extra_sources + [
        "-o", str(executable),
        "-framework", "UIKit", "-framework", "Foundation",
        "-framework", "CoreGraphics", "-framework", "SceneKit",
        "-framework", "AVFoundation", "-framework", "AVKit",
        "-framework", "Speech", "-framework", "QuartzCore",
        "-framework", "OpenGLES", "-framework", "GLKit",
        "-Wl,-dead_strip",
    ] + extra_cflags + extra_ldflags
    for flag in b.get("linker_flags", []):
        command.append(flag)
    run(command, cwd=project)

    # clang emits a .dSYM bundle next to the executable on Darwin targets.
    # It is not needed inside the .app payload.
    for dsym in app_dir.glob("*.dSYM"):
        if dsym.is_dir():
            shutil.rmtree(dsym)

    with plist_source.open("rb") as f:
        info = plistlib.load(f)
    info.update({
        "CFBundleExecutable": app_name,
        "CFBundleIdentifier": bundle_id,
        "CFBundleName": app_name,
        "CFBundlePackageType": "APPL",
        "MinimumOSVersion": b.get("minimum_ios", "10.0"),
        "LSRequiresIPhoneOS": True,
    })
    with (app_dir / "Info.plist").open("wb") as f:
        plistlib.dump(info, f)
    (app_dir / "PkgInfo").write_bytes(b"APPL????")

    # Copy image assets from the project root into the app bundle.
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg"):
        for res in project.glob(pattern):
            shutil.copy2(str(res), str(app_dir))

    # Copy standard resource directories plus anything listed in build.resources.
    resources = b.get("resources", [])
    if not isinstance(resources, list):
        raise SystemExit("build.resources must be a list of paths.")
    seen = set()
    for rel in ["www", "models", "assets"] + resources:
        if rel in seen:
            continue
        seen.add(rel)
        srcdir = project / rel
        if not srcdir.exists():
            continue
        dest = app_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            if dest.is_dir():
                shutil.rmtree(str(dest))
            else:
                dest.unlink()
        if srcdir.is_dir():
            shutil.copytree(str(srcdir), str(dest), symlinks=True)
        else:
            shutil.copy2(str(srcdir), str(dest))

    payload = build_dir / "Payload"
    payload.mkdir()
    moved_app = payload / app_dir.name
    shutil.move(str(app_dir), str(moved_app))

    ldid_binary = b.get("ldid")
    if not ldid_binary:
        # Check bundled toolchain or system path
        toolchain_ldid = Path(__file__).parent / "toolchain" / "linux" / "iphone" / "bin" / "ldid"
        if toolchain_ldid.is_file():
            ldid_binary = str(toolchain_ldid)
        elif shutil.which("ldid"):
            ldid_binary = "ldid"

    if ldid_binary:
        app_binary = moved_app / app_name
        print(f"Signing {app_binary} with ldid...")
        run([ldid_binary, "-S", str(app_binary)])

    ipa = build_dir / f"{app_name}.ipa"
    with zipfile.ZipFile(ipa, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in payload.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(build_dir))
    print(f"Created: {ipa}")
    print("IPA is not automatically signed. Device installation depends on your jailbreak/install tools.")


def deploy(project, args):
    project = Path(project).resolve()
    cfg = load_config(args.config)
    device = cfg.get("device", {})
    host = args.host or device.get("host")
    user = args.user or device.get("user", "root")
    installer = args.installer or device.get("installer", "ipainstaller")
    remote_ipa = device.get("remote_ipa", "/var/mobile/linuxiosbuilder.ipa")
    if not host:
        raise SystemExit("Set device.host in config or pass --host.")
    app_name = args.name or cfg.get("build", {}).get("app_name") or project.name
    ipa = project / "build" / f"{app_name}.ipa"
    if not ipa.is_file():
        raise SystemExit(f"IPA missing: {ipa}; run build first.")
    run(["scp", str(ipa), f"{user}@{host}:{remote_ipa}"])
    remote_command = f"{shlex.quote(installer)} {shlex.quote(remote_ipa)}"
    run(["ssh", f"{user}@{host}", remote_command])
    print("Remote installer exited successfully.")


def main():
    parser = argparse.ArgumentParser(prog="linuxios", description="Linux iOS IPA builder")
    parser.add_argument("--config", default="linuxios.toml")
    subs = parser.add_subparsers(dest="command", required=True)

    p_new = subs.add_parser("new", help="create an Objective-C project from the template")
    p_new.add_argument("name")

    p_build = subs.add_parser("build", help="compile and package an IPA")
    p_build.add_argument("--config", default="linuxios.toml")
    p_build.add_argument("--project", default=".")
    p_build.add_argument("--sdk")
    p_build.add_argument("--target")
    p_build.add_argument("--name")
    p_build.add_argument("--bundle-id")

    p_deploy = subs.add_parser("deploy", help="copy IPA to device and run installer")
    p_deploy.add_argument("--config", default="linuxios.toml")
    p_deploy.add_argument("--project", default=".")
    p_deploy.add_argument("--host")
    p_deploy.add_argument("--user")
    p_deploy.add_argument("--installer")
    p_deploy.add_argument("--name")

    args = parser.parse_args()
    if args.command == "new":
        new_project(args.name)
    elif args.command == "build":
        build(args.project, args)
    elif args.command == "deploy":
        deploy(args.project, args)


if __name__ == "__main__":
    main()
