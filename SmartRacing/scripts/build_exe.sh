#!/usr/bin/env bash
# PyInstaller one-dir build for the CURRENT OS (a Windows .exe must be built on Windows).
set -e
cd "$(dirname "$0")/.."
. .venv/bin/activate 2>/dev/null || true
pyinstaller --noconfirm --clean --onedir --windowed --name SmartRacing \
  --add-data "$PWD/data:data" --distpath Executable --workpath build/pyi --specpath build main.py
echo "built: Executable/SmartRacing"
