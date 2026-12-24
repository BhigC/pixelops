#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENDOR_DIR="${ROOT_DIR}/vendor/llama-cpp"
MODELS_DIR="${ROOT_DIR}/models"
HOST="${VISIONPSY_HOST:-127.0.0.1}"
PORT="${VISIONPSY_PORT:-8080}"
MODEL_FILE="${VISIONPSY_GGUF:-VisionPsy2-850M-q8_0.gguf}"
MMPROJ_FILE="${VISIONPSY_MMPROJ:-mmproj-VisionPsy2-850M-q8.gguf}"

if [[ -n "${LLAMA_SERVER_BIN:-}" ]]; then
  SERVER_BIN="${LLAMA_SERVER_BIN}"
elif command -v llama-server >/dev/null 2>&1; then
  SERVER_BIN="$(command -v llama-server)"
else
  SERVER_BIN="$(find "${VENDOR_DIR}" -type f -name "llama-server" -perm -111 2>/dev/null | head -n 1 || true)"
fi

if [[ -z "${SERVER_BIN}" || ! -x "${SERVER_BIN}" ]]; then
  echo "llama-server binary not found. Run: bash scripts/setup_llama_m1.sh" >&2
  exit 1
fi

LIB_DIR="$(dirname "${SERVER_BIN}")"
export DYLD_LIBRARY_PATH="${LIB_DIR}:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="${LIB_DIR}:${LD_LIBRARY_PATH:-}"

exec "${SERVER_BIN}" \
  -m "${MODELS_DIR}/${MODEL_FILE}" \
  --mmproj "${MODELS_DIR}/${MMPROJ_FILE}" \
  --host "${HOST}" \
  --port "${PORT}" \
  --jinja \
  -ngl 99 \
  -c 8192 \
  --chat-template-kwargs '{"enable_thinking":false}'
