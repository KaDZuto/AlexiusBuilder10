# AlexiusBuilder10

A Linux-first builder for native Objective-C/UIKit applications targeting
jailbroken 64-bit iOS 10 devices (tested with an iPad mini 2, iOS 10.3.3,
ARM64). It compiles with clang, packages a `.app` into an `.ipa`, signs it
with `ldid`, and can deploy it to a device over SSH.

No macOS and no Xcode are required.

## Requirements

- Linux x86_64 or aarch64
- Python 3.11+
- `curl`, `git`, `tar`, `xz`
- On Arch/Omarchy:

```bash
sudo pacman -S --needed clang lld llvm python openssh zip git base-devel
```

## Quick start

```bash
git clone https://github.com/KaDZuto/AlexiusBuilder10.git
cd AlexiusBuilder10

# Downloads the clang/ld64/ldid toolchain and the iPhoneOS10.3 SDK.
./scripts/setup-toolchain.sh

# Creates linuxios.toml if it does not exist.
# Build the sample app:
python3 linuxios.py new HelloPad
python3 linuxios.py build --project HelloPad
```

The result is `HelloPad/build/HelloPad.ipa`.

The setup script installs:

- toolchain: `toolchain/linux/iphone/` (clang 11.1, ld64, ldid)
- SDK: `sdks/theos-sdks/iPhoneOS10.3.sdk`

Both directories are ignored by git. Apple SDK files are not redistributed
by this repository; the setup script fetches them from
[theos/sdks](https://github.com/theos/sdks), and their use is subject to
Apple's SDK license. The prebuilt toolchain comes from
[L1ghtmann/llvm-project](https://github.com/L1ghtmann/llvm-project).

## Create a project

```bash
python3 linuxios.py new MyApp
```

This copies `templates/objc/` and fills in `Info.plist`. Add your `.m` or
`.mm` files next to `main.m`, edit `Info.plist`, then build:

```bash
python3 linuxios.py build --project MyApp
```

By default every `.m`/`.mm` file in the project root is compiled. To pick
sources explicitly, set `build.sources` in `linuxios.toml`:

```toml
[build]
sources = ["main.m", "AppDelegate.m", "MainViewController.m"]
```

Images (`png`, `jpg`, `jpeg`, `gif`, `svg`) in the project root are copied
into the app bundle. Directories named `www`, `models`, and `assets` are
copied recursively; list extra files or directories in `build.resources`:

```toml
[build]
resources = ["sounds", "data/config.json"]
```

If `live2d_native/` exists in the project, the builder adds its headers and
`lib/libLive2D.a`, compiles `L2DPhysics.cpp`, `L2DExpressionMotion.cpp`, and
`L2DEyeBlink.cpp` from `live2d_native/framework/`, and uses `clang++`.

Useful options:

```bash
python3 linuxios.py build --project MyApp --sdk /path/to/iPhoneOS10.3.sdk
python3 linuxios.py build --project MyApp --bundle-id com.example.myapp
python3 linuxios.py build --project MyApp --target arm64-apple-ios10.0
```

## Configuration

Copy `linuxios.toml.example` to `linuxios.toml` (the setup script does this
for you) and edit it:

```toml
[build]
target = "arm64-apple-ios10.0"
minimum_ios = "10.0"
# app_name defaults to the project directory name.
# bundle_id defaults to dev.example.<lowercase app_name>.
# app_name = "HelloPad"
# bundle_id = "dev.example.hellopad"

[device]
host = "ipad.local"
user = "root"
installer = "ipainstaller"
remote_ipa = "/var/mobile/linuxiosbuilder.ipa"
```

`linuxios.toml` is ignored by git. If `sdk` or `clang` are omitted, the
builder uses the toolchain and SDK installed by `scripts/setup-toolchain.sh`.
You can also set the SDK path with `--sdk` or the `IOS_SDK` environment
variable.

## Deploy over SSH

Set `device.host` to the device's LAN address, make sure SSH is reachable,
and install an IPA installer on the device (for example `ipainstaller` plus
AppSync Unified):

```bash
python3 linuxios.py deploy --project MyApp --config linuxios.toml
```

The deploy command copies the IPA with `scp` and runs the configured
installer over `ssh`. It does not bypass code signing by itself.

## Project layout

```
AlexiusBuilder10/
├── linuxios.py                 # CLI: new, build, deploy
├── linuxios.toml.example       # configuration template
├── templates/objc/             # Objective-C project template
├── scripts/
│   ├── setup-toolchain.sh      # downloads toolchain + SDK
│   └── omarchy-prereqs.sh      # host packages for Arch/Omarchy
├── docs/
│   ├── SDK_AND_TOOLCHAINS.md
│   ├── APP_SCOPE_AND_DEVICE_SAFETY.md
│   └── ROADMAP.md
├── task.md                     # project tasks (iCraft10, Minecraft, Android backend)
└── LICENSE                     # MITNC-1.0
```

## Current limitations

- Objective-C/Objective-C++ only; no Swift, storyboards, asset catalogs, or
  Xcode project parsing.
- Sources must be `.m`/`.mm` files in the project root unless listed in
  `build.sources`. C/C++ files are not discovered automatically.
- IPA assembly and `ldid` pseudo-signing work, but successful linking depends
  on a compatible SDK and toolchain.
- Installation depends on the jailbreak and installed tools. AppSync Unified
  plus an IPA installer is the usual combination.

## License

MITNC-1.0 (MIT + NO CLAUDE). See [LICENSE](LICENSE).
