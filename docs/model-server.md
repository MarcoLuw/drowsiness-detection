# Model server

`deploy/model-server/` runs a vision model with llama.cpp. It is independent of the product, which only knows its host and port. To run it on another computer, copy that folder.

| | Linux (NVIDIA) | Windows (Vulkan) |
|---|---|---|
| Download, once | `bash setup.sh` | `powershell -ExecutionPolicy Bypass -File setup.ps1` |
| Start | `bash run.sh` | `powershell -ExecutionPolicy Bypass -File run.ps1` |

All options are in `server.config`. The scripts need no administrator rights.

## Check it

`curl http://127.0.0.1:8080/health` answers `{"status":"ok"}` once the model is loaded.

## Run setup again

Setup skips what is complete, and continues an interrupted model download. Each llama.cpp version and model revision has its own folder, so changing one in `server.config` downloads the new one and keeps the old one. To start from zero, delete `runtime/`, `models/` and `downloads/`.

## Use it from another computer

Set `HOST=0.0.0.0` in `server.config`, and start it with a key:

```
LLAMA_API_KEY=<key> bash run.sh
```

In the product, set `model.host` and `model.port`, and put the same key in `APP_SECRETS__MODEL_API_KEY`. The connection is plain HTTP, so use it only on a trusted network.
