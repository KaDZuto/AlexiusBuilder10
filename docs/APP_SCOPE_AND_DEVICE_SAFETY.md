# App scope and device safety

Target: jailbroken iPad mini 2, iOS 10.3.3, ARM64.

## Feasibility matrix (initial assessment)

| App type | Practicality on iOS 10.3.3 | Main caveat |
|---|---|---|
| Simple native UIKit utilities | Good | Old SDK/API availability |
| 2D games | Good | Use a compatible engine/runtime or SpriteKit |
| 3D games | Possible | Metal support, GPU/engine version and memory limits; test on A7 |
| VLESS/Xray client | Possible but advanced | Core must be ported/built for ARM64; tunnel/network extension APIs and jailbreak integration differ |
| AmneziaWG | Advanced | Kernel/WireGuard implementation, tun interface and jailbreak/kernel compatibility; cannot assume modern iOS app code works |
| YouTube client | Not a simple native build | Official app/source is not generally open; API, TLS, auth, DRM and old OS limitations. Build an independent client only within API/terms constraints |

## Keep the iPad safe

- Build on Linux; do not run compilers or install toolchains on the iPad.
- Start with small, non-privileged apps and a test user/data set.
- Keep a full backup and know your jailbreak recovery/restore path before changing system files.
- Do not install unknown system daemons, kernel extensions, or tweaks as part of the first iteration.
- Prefer ordinary app bundle installs; avoid modifying boot, launchd, SpringBoard, or system frameworks.
- Use SSH keys, restrict SSH to LAN, and avoid exposing root SSH to the internet.
- Track app memory/CPU and avoid background loops; A7 hardware is old and memory constrained.
- A jailbreak can make installation easier but does not make arbitrary binaries safe.
