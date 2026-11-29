#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${REPO_ROOT}/third_party/CybORG_plus_plus"

if [ -d "${TARGET_DIR}" ]; then
    echo "CybORG_plus_plus already exists at ${TARGET_DIR}"
else
    mkdir -p "${REPO_ROOT}/third_party"
    git clone --depth 1 https://github.com/alan-turing-institute/CybORG_plus_plus.git "${TARGET_DIR}"
fi

echo "MiniCAGE source available at: ${TARGET_DIR}/mini_CAGE"
