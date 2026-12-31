#!/usr/bin/env bash
# Download llama.cpp and the model. Safe to run again: finished parts are skipped.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
source ./server.config

build="$LLAMA_VERSION-$LLAMA_LINUX_BUILD"
runtime="$RUNTIME_DIR/$build"
model_dir="$MODELS_DIR/$MODEL_REPO/$MODEL_REVISION"

fail() {
    echo "Error: $*" >&2
    exit 1
}

download() { # url, file, extra curl options
    curl --fail --location --retry "$DOWNLOAD_RETRIES" --output "$2" "${@:3}" "$1"
}

setup_runtime() {
    if [[ -d "$runtime" ]]; then
        echo "llama.cpp: already there"
        return
    fi

    local name="llama-$LLAMA_VERSION-bin-$LLAMA_LINUX_BUILD.tar.gz"
    local archives=("$name")
    # CUDA builds have the CUDA libraries in a second archive
    if [[ "$LLAMA_LINUX_BUILD" == *cuda* ]]; then
        archives+=("cudart-$name")
    fi

    # Unpack to a temporary folder, so that $runtime only exists when complete
    local unpacked="$runtime.tmp"
    rm -rf "${RUNTIME_DIR:?}/${build:?}.tmp"
    mkdir -p "$DOWNLOAD_DIR" "$unpacked"

    local archive
    for archive in "${archives[@]}"; do
        echo "llama.cpp: downloading $archive"
        download "$LLAMA_RELEASE_URL/$LLAMA_VERSION/$archive" "$DOWNLOAD_DIR/$archive"
        tar -xzf "$DOWNLOAD_DIR/$archive" -C "$unpacked" --strip-components=1
        rm "${DOWNLOAD_DIR:?}/${archive:?}"
    done

    # Start it once, to find a missing file or system library now and not in run.sh
    LD_LIBRARY_PATH="$unpacked${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$unpacked/llama-server" --version ||
        fail "llama-server does not start on this computer, see the message above"
    mv "$unpacked" "$runtime"
    echo "llama.cpp: ready"
}

matches() { # file, sha256
    [[ -f "$1" ]] && echo "$2  $1" | sha256sum --check --status
}

setup_model_file() { # file name, sha256
    local target="$model_dir/$1"
    if [[ -f "$target" ]]; then
        echo "$1: already there"
        return
    fi

    # Download to a .part file, so that $target only exists when checked
    local part="$target.part"
    mkdir -p "$model_dir"
    if ! matches "$part" "$2"; then
        echo "$1: downloading"
        download "$MODEL_HUB_URL/$MODEL_REPO/resolve/$MODEL_REVISION/$1" "$part" --continue-at -
        if ! matches "$part" "$2"; then
            rm "${model_dir:?}/${1:?}.part"
            fail "$1 does not match its SHA256 in server.config, deleted. Run setup again."
        fi
    fi
    mv "$part" "$target"
    echo "$1: ready"
}

setup_runtime
setup_model_file "$MODEL_FILE" "$MODEL_SHA256"
setup_model_file "$MMPROJ_FILE" "$MMPROJ_SHA256"
echo "Setup done. Start the server with: bash run.sh"
