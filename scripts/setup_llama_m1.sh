#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENDOR_DIR="${ROOT_DIR}/vendor/llama-cpp"
MODELS_DIR="${ROOT_DIR}/models"
LLAMA_TAG="${LLAMA_TAG:-b13683}"
HF_BASE="https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main"

mkdir -p "${VENDOR_DIR}" "${MODELS_DIR}"

find_llama_server() {
  if command -v llama-server >/dev/null 2>&1; then
    command -v llama-server
    return 0
  fi
  local found
  found="$(find "${VENDOR_DIR}" -type f -name "llama-server" -perm -111 2>/dev/null | head -n 1 || true)"
  if [[ -n "${found}" ]]; then
    echo "${found}"
    return 0
  fi
  return 1
}

if ! find_llama_server >/dev/null; then
  OS_NAME="$(uname -s)"
  ARCH_NAME="$(uname -m)"
  if [[ "${OS_NAME}" == "Darwin" && "${ARCH_NAME}" == "arm64" ]]; then
    ARCHIVE="llama-${LLAMA_TAG}-bin-macos-arm64.tar.gz"
    URL="https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_TAG}/${ARCHIVE}"
    TMP_TAR="${VENDOR_DIR}/${ARCHIVE}.part"
    echo "Downloading prebuilt llama.cpp (${LLAMA_TAG}) for macOS arm64..."
    curl -fL --retry 3 -o "${TMP_TAR}" "${URL}"
    tar -xzf "${TMP_TAR}" -C "${VENDOR_DIR}"
    rm -f "${TMP_TAR}"
  else
    echo "Please install llama.cpp (>= b11938) or place llama-server on PATH for ${OS_NAME}/${ARCH_NAME}." >&2
    exit 1
  fi
fi

download_model() {
  local fname="$1"
  local dest="${MODELS_DIR}/${fname}"
  if [[ -s "${dest}" ]]; then
    echo "Already present: ${dest}"
    return 0
  fi
  local tmp="${dest}.part"
  echo "Downloading ${fname}..."
  curl -fL --retry 3 -C - -o "${tmp}" "${HF_BASE}/${fname}"
  mv "${tmp}" "${dest}"
}

download_model "mmproj-VisionPsy2-850M-q8.gguf"
download_model "VisionPsy2-850M-q8_0.gguf"
download_model "VisionPsy2-850M-q4_k_m-imat.gguf"

SERVER_BIN="$(find_llama_server)"
echo "Ready: ${SERVER_BIN}"
ls -lh "${MODELS_DIR}"/*.gguf
