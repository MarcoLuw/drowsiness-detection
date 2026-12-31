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
| `services.listen_host` | Who can reach the services. `127.0.0.1` = this computer only, `0.0.0.0` = other machines or containers too |
| `services.screening`, `services.supervisor` | `host` and `port` where the other parts find each service |
| `services.timeout_seconds`, `services.max_retries` | Calls between the services |
| `model.host`, `model.port` | Address of the model server |
| `model.timeout_seconds`, `model.max_retries` | Calls to the model server |
| `model.prompt_method` | `zero_shot` or `few_shot`, see [prompts](../config/prompts/README.md) |
| `model.temperature`, `seed`, `max_tokens`, `top_logprobs` | Sent with each request |
| `model.drowsy_threshold` | Drowsy at or above it is denied, below it goes to the supervisor. **0.80 is a placeholder**: tune it again when the model or the prompt changes |
| `upload.max_size_mb` | Largest photo. Also change `maxUploadSize` in `.streamlit/config.toml` |
| `upload.max_requests_per_minute` | Limit of the screening service |
| `photos.store` | `false`: a borderline photo is deleted after the decision, the others are never saved |
| `photos.retention_days` | Older photos are deleted |
| `quality.checks` | See [photo quality checks](quality-checks.md) |
| `ui.max_failed_attempts` | Bad photos in a row before starting again |
| `ui.check_timeout_seconds` | How long the page waits for a check |
| `storage.data_dir` | Databases and photos |
| `logging.*` | Level, folder, file size, number of old files |

## Secrets

| Name | Meaning |
|---|---|
| `APP_SECRETS__INTERNAL_API_KEY` | Shared by the services, at least 32 characters |
| `APP_SECRETS__MODEL_API_KEY` | Only if the model server has a key |

## Docker

`compose.yaml` sets the service addresses. The model host defaults to `host.docker.internal`, the computer running Docker. To change it, set `APP_MODEL__HOST` in `.env`; do not use `127.0.0.1` there, because inside a container it means the container itself. To change a service port, set it in `.env` too, for example `APP_SERVICES__SCREENING__PORT=9001`.

The page's address and port are in `.streamlit/config.toml`, Streamlit's own configuration file.
