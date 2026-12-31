#!/usr/bin/env bash
# Start the model server in this terminal. Stop it with Ctrl+C. Downloads nothing.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
source ./server.config

runtime="$RUNTIME_DIR/$LLAMA_VERSION-$LLAMA_LINUX_BUILD"
model_dir="$MODELS_DIR/$MODEL_REPO/$MODEL_REVISION"

for file in "$runtime/llama-server" "$model_dir/$MODEL_FILE" "$model_dir/$MMPROJ_FILE"; do
    if [[ ! -f "$file" ]]; then
        echo "Error: $file not found. Run setup first: bash setup.sh" >&2
        exit 1
    fi
done

# If a connection opens, something already listens there
if (exec 3<>"/dev/tcp/$HOST/$PORT") 2>/dev/null; then
    echo "Error: $HOST:$PORT is already in use. Is the server already running?" >&2
    exit 1
fi

# The shared libraries are next to llama-server
export LD_LIBRARY_PATH="$runtime${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

exec "$runtime/llama-server" \
    --model "$model_dir/$MODEL_FILE" \
    --mmproj "$model_dir/$MMPROJ_FILE" \
    --host "$HOST" \
    --port "$PORT" \
    --n-gpu-layers "$GPU_LAYERS" \
    --parallel "$PARALLEL" \
    --ctx-size "$CONTEXT_SIZE" \
    --reasoning "$REASONING"
