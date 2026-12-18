#!/usr/bin/env bash
set -euo pipefail
sudo pacman -S --needed clang lld llvm python openssh zip git base-devel
python --version
clang --version
