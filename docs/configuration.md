# Configuration

| Where | What |
|---|---|
| `config/settings.yaml` | Every option |
| `.env` | Secrets, and changes for one computer |

Environment variables win over `.env`, which wins over `settings.yaml`. A name is `APP_` plus the path of the option, with `__` between the levels:

```
APP_MODEL__PROMPT_METHOD=few_shot      # model.prompt_method
```

A wrong or misspelt option stops the service when it starts. Restart the services after a change.

## Options

| Option | Meaning |
|---|---|
| `services.*_url` | Where the services find each other |
| `model.base_url` | Address of llama-server |
| `model.active` | Which entry of `model.options` to use. It selects the threshold only: the model itself is the one your server runs |
| `model.prompt_method` | `zero_shot` or `few_shot`, see [prompts](../config/prompts/README.md) |
| `model.options.<model>.drowsy_threshold` | Drowsy at or above it is denied, below it goes to the supervisor. One value per prompt method. **0.80 is a placeholder** |
| `upload.max_size_mb` | Largest photo. Also change `maxUploadSize` in `.streamlit/config.toml` |
| `upload.max_requests_per_minute` | Limit of the screening service |
| `photos.store` | `false`: a borderline photo is deleted after the decision, the others are never saved |
| `photos.retention_days` | Older photos are deleted |
| `quality.checks` | See [photo quality checks](quality-checks.md) |
| `ui.max_failed_attempts` | Bad photos in a row before starting again |
| `storage.data_dir` | Databases and photos |
| `logging.*` | Level, folder, file size, number of old files |

## Secrets

| Name | Meaning |
|---|---|
| `APP_SECRETS__INTERNAL_API_KEY` | Shared by the services, at least 32 characters |
| `APP_SECRETS__MODEL_API_KEY` | Only if the model server has a key |

## Docker

`compose.yaml` sets the service addresses. The model address defaults to `http://host.docker.internal:8080`, the computer running Docker. To change it, set `APP_MODEL__BASE_URL` in `.env`; do not use `127.0.0.1` there, because inside a container it means the container itself.
