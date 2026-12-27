#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_VERSION="1.1.0"

detect_installed_version() {
    python3 - << 'PY' 2>/dev/null || true
try:
    from importlib.metadata import PackageNotFoundError, version
    try:
        print(version("clock"))
    except PackageNotFoundError:
        pass
except Exception:
    pass
PY
}

EXISTING_VERSION="$(detect_installed_version)"

if [[ -n "${EXISTING_VERSION}" ]]; then
    if [[ ! -t 0 ]]; then
        echo "기존 clock 버전(${EXISTING_VERSION})이 설치돼 있습니다."
        echo "비대화형(non-TTY) 환경이므로 자동으로 덮어쓰지 않습니다. 업그레이드하려면: python3 -m pip install --upgrade ."
        exit 0
    fi

    read -r -p "기존 clock 버전(${EXISTING_VERSION})이 설치돼 있습니다. v${TARGET_VERSION}으로 덮어쓸까요? [Y/N]: " answer
    case "${answer}" in
        [Yy])
            echo "v${TARGET_VERSION}으로 업그레이드합니다..."
            python3 -m pip install --upgrade "${SCRIPT_DIR}"
            ;;
        *)
            echo "설치를 취소했습니다. 기존 clock 버전(${EXISTING_VERSION})을 유지합니다."
            exit 0
            ;;
    esac
else
    echo "clock v${TARGET_VERSION}을 새로 설치합니다..."
    python3 -m pip install --upgrade "${SCRIPT_DIR}"
fi
