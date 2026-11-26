#!/usr/bin/env bash
# ==============================================================================
# Build Script for PythonSuperMario Executable (PyInstaller)
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "================================================================="
echo " Building PythonSuperMario Executable"
echo " Directory: $SCRIPT_DIR"
echo "================================================================="

# 1. Check or activate virtual environment
if [ -d ".venv" ]; then
    echo "[+] Activating virtual environment (.venv)..."
    source .venv/bin/activate
elif [ -d "../projects/PythonSuperMario/.venv" ]; then
    echo "[+] Activating virtual environment (../projects/PythonSuperMario/.venv)..."
    source ../projects/PythonSuperMario/.venv/bin/activate
else
    echo "[-] Virtual environment not found. Please create one with 'python3 -m venv .venv'."
    exit 1
fi

# 2. Run PyInstaller
echo "[+] Running PyInstaller..."
pyinstaller --noconfirm --onedir --console \
    --name "SuperMario" \
    --add-data "resources:resources" \
    --add-data "source/data:source/data" \
    main.py

# 3. PyInstaller 6+ places add-data into _internal/. Copy to dist root for naked relative paths
echo "[+] Ensuring assets are linked in executable directory..."
cp -rn dist/SuperMario/_internal/resources dist/SuperMario/ 2>/dev/null || true
cp -rn dist/SuperMario/_internal/source dist/SuperMario/ 2>/dev/null || true

echo "================================================================="
echo "[✓] Build Complete!"
echo " Executable created at: $SCRIPT_DIR/dist/SuperMario/SuperMario"
echo " To launch: cd dist/SuperMario && ./SuperMario"
echo "================================================================="
