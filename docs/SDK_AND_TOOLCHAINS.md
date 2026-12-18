# SDK and toolchain acquisition

## Automatic setup

Run:

```bash
./scripts/setup-toolchain.sh
```

The script downloads the prebuilt clang 11.1 / ld64 / ldid toolchain from
`L1ghtmann/llvm-project` (tag `test-210562a`) into `toolchain/linux/iphone/`,
clones [theos/sdks](https://github.com/theos/sdks) with a sparse checkout of
`iPhoneOS10.3.sdk` into `sdks/theos-sdks/`, and creates `linuxios.toml` from
`linuxios.toml.example`.

Both directories are ignored by git. Nothing is installed on the iPad; the
toolchain runs on the Linux host only.

## No bundled Apple SDK

This repository does not contain Apple iOS SDK files. Apple's SDK is
proprietary and is normally supplied inside Xcode. The setup script fetches
the patched SDK from `theos/sdks`; its use remains subject to Apple's SDK
license. You can also extract a relevant `iPhoneOS*.sdk` directory from a
source you are entitled to use and point `build.sdk` (or `--sdk`) to it.

Official Apple developer downloads: https://developer.apple.com/download/all/
Xcode overview/download entry: https://developer.apple.com/xcode/

For legacy iOS 10.3-era SDK, a compatible Xcode release and its SDK are needed. Apple's download portal availability can depend on account/login and may change. Do not download random repackaged SDKs from unknown mirrors.

## Linux-side tooling references

- LLVM/Clang: https://clang.llvm.org/
- Theos (jailbreak development): https://github.com/theos/theos
- xtool (modern Swift-on-Linux workflow): https://github.com/xtool-org/xtool
- rcodesign: https://github.com/indygreg/apple-platform-rs
- Legacy Linux iOS toolchain (historical, inspect compatibility): https://github.com/darmie/ios-toolchain-based-on-clang-for-linux

A modern Linux clang does not automatically mean a valid Apple cross-toolchain: UIKit headers, Apple framework stubs, Mach-O linker support, SDK metadata, and deployment-target compatibility must all line up. Verify against a real SDK and test IPA on-device.

## Device target

iPad mini 2 uses Apple A7 / ARM64. For iOS 10.3.3, start with `arm64-apple-ios10.0` (deployment minimum 10.0) and test against the SDK/toolchain. This is a build target recommendation, not a guarantee of compatibility for arbitrary dependencies.
