# Drowsiness detection

Checks one photo of a person and answers **allow**, **deny** or **borderline**. A supervisor decides the borderline cases.

- **Gate:** take a photo with the camera, or choose a picture.
- **Supervisor:** see the borderline photo and what the model saw, then allow or deny.

## Quick start

Requires [uv](https://docs.astral.sh/uv/). uv installs Python 3.13 if needed.

```
uv sync
uv run python -m scripts.download_face_model
```

Copy `.env.example` to `.env` and set `APP_SECRETS__INTERNAL_API_KEY`.

Start each part in its own terminal, from this folder:

```
uv run python -m scripts.fake_model_server --p-drowsy 0.64
uv run python -m services.supervisor.main
uv run python -m services.screening.main
uv run python -m streamlit run ui/app.py
```

Open http://127.0.0.1:8501. The fake model server gives a fixed answer, to try the product without a GPU. To use a real model, start the [model server](#model-server) instead of the first command.

### With Docker

Create `.env` as above, start the model server on the same computer, then:

```
docker compose up --build
```

## Model server

Set the model and options in `deploy/model-server/server.config`, then:

```
cd deploy/model-server
bash setup.sh   # download llama.cpp and the model, once
bash run.sh     # start the server
```

On Windows, use `setup.ps1` and `run.ps1`. More in [model server](docs/model-server.md).

## Configuration

Options are in `config/settings.yaml` and secrets in `.env`. See [configuration](docs/configuration.md).

## Tests

```
uv run pytest
uv run ruff check .
```

## Project structure

```
ui/                   Streamlit page: gate and supervisor
services/screening/   photo quality, model call, decision
services/supervisor/  borderline cases
schema/               data exchanged between the services
config/               settings and prompts
common/  loggers/     code shared by the services
deploy/model-server/  optional: run a model with llama.cpp
scripts/              face model download, fake model, quality measurements
tests/unit/
```

## Documentation

- [Architecture](docs/architecture.md)
- [API](docs/api.md)
- [Configuration](docs/configuration.md)
- [Model server](docs/model-server.md)
- [Photo quality checks](docs/quality-checks.md)
- [Security and privacy](docs/security-privacy.md)
- [Decision log](docs/decision-log/)

## Limits

- This is a demo, not a safety device. One photo cannot prove that a person is alert.
- The page has no login. Keep it on your own computer.
