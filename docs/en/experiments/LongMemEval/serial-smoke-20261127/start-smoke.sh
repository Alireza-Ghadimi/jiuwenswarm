#!/usr/bin/env bash
# Local companion service for the GB10 MemT launcher.
set -euo pipefail
runtime="${MEMT_RUNTIME_DIR:-$HOME/.cache/mem-jiuwen}"
venv="$runtime/hindsight-venv"
if [[ "${1:-}" == "--install" ]]; then
  uv_bin="${UV_BIN:-$runtime/bootstrap/bin/uv}"
  [[ -x "$venv/bin/python" ]] || "$uv_bin" venv --python /usr/bin/python3 "$venv"
  "$uv_bin" pip install --python "$venv/bin/python" 'hindsight-api-slim[embedded-db,local-onnx]==1.0.0' 'flashrank>=0.2,<0.3'
  "$uv_bin" pip install --python "$runtime/swarm-venv/bin/python" 'hindsight-client==1.0.0'
  weights="$runtime/hindsight-bge"
  mkdir -p "$weights"
  revision=5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
  for file in onnx/model.onnx tokenizer.json config.json tokenizer_config.json special_tokens_map.json; do
    dest="$weights/${file##*/}"
    if [[ ! -s "$dest" ]]; then
      tmp=$(mktemp "$dest.XXXXXX")
      curl -fsSL --retry 3 "https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$revision/$file" -o "$tmp" && mv "$tmp" "$dest" || { rm -f "$tmp"; exit 1; }
    fi
  done
fi
if [[ ! -x "$venv/bin/hindsight-api" ]]; then
  echo "Install Hindsight with $0 --install" >&2
  exit 1
fi
url=http://127.0.0.1:8892
unit=lme-serial-hindsight-smoke.service
if ! systemctl --user is-active --quiet "$unit"; then
  systemd-run --user --collect --unit="$unit" --service-type=exec \
    --setenv=HINDSIGHT_API_DATABASE_URL=pg0://lme-serial-smoke-1127:5435 \
    --setenv=HINDSIGHT_API_REFLECT_MAX_CONTEXT_TOKENS=16384 --setenv=HINDSIGHT_API_REFLECT_MAX_COMPLETION_TOKENS=4096 \
    --setenv=HINDSIGHT_API_RETAIN_MAX_COMPLETION_TOKENS=4096 --setenv=HINDSIGHT_API_LLM_MAX_CONCURRENT=1 \
    --setenv=HINDSIGHT_API_WORKER_MAX_SLOTS=1 --setenv=HINDSIGHT_API_WORKER_CONSOLIDATION_RESERVED_SLOTS=0 --setenv=HINDSIGHT_API_RETAIN_MAX_CONCURRENT=1 --setenv=HINDSIGHT_API_RETAIN_STORE_MAX_CONCURRENT=1 --setenv=HINDSIGHT_API_LLM_PROVIDER=openai --setenv=HINDSIGHT_API_LLM_API_KEY=local \
    --setenv=HINDSIGHT_API_LLM_MODEL=MemTensor/MemT-1.0-Nano \
    --setenv=HINDSIGHT_API_LLM_BASE_URL=http://127.0.0.1:30000/v1 \
    --setenv=HINDSIGHT_API_EMBEDDINGS_PROVIDER=onnx \
    --setenv=HINDSIGHT_API_EMBEDDINGS_ONNX_MODEL_ID=BAAI/bge-small-en-v1.5 \
    --setenv=HINDSIGHT_API_EMBEDDINGS_ONNX_POOLING=cls \
    --setenv=HINDSIGHT_API_EMBEDDINGS_ONNX_QUERY_PREFIX= --setenv=HINDSIGHT_API_EMBEDDINGS_ONNX_PASSAGE_PREFIX= \
    --setenv="HINDSIGHT_API_EMBEDDINGS_ONNX_MODEL_PATH=$runtime/hindsight-bge/model.onnx" \
    --setenv="HINDSIGHT_API_EMBEDDINGS_ONNX_TOKENIZER_NAME_OR_PATH=$runtime/hindsight-bge" \
    --setenv=HINDSIGHT_API_RERANKER_PROVIDER=flashrank \
    -- "$venv/bin/hindsight-api" --host 127.0.0.1 --port 8892 || systemctl --user is-active --quiet "$unit"
fi
echo "Waiting for Hindsight at $url. Startup log: journalctl --user -u $unit -f"
for ((attempt=0; attempt<180; attempt++)); do
  if curl -fsS --max-time 4 "$url/health" 2>/dev/null | python3 -c 'import json,sys; sys.exit(json.load(sys.stdin).get("status") != "healthy")' 2>/dev/null; then
    echo "Hindsight ready at $url"
    exit 0
  fi
  systemctl --user is-active --quiet "$unit" || break
  sleep 2
done
journalctl --user -u "$unit" -n 12 --no-pager >&2
exit 1
