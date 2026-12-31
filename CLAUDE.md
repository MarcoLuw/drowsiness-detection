# Drowsiness detection

Checks one photo and answers allow, deny or borderline; a supervisor decides borderline cases.
Overview: `README.md`. Design: `docs/architecture.md`. Reasons for decisions: `docs/decision-log/`.

## Working with the user

- Discuss before implementing: present the approach, and wait for the user's explicit approval before changing any file. An answer to a question is not an approval.
- Leave decisions to the user: give the options and a recommendation, then ask.
- Explain every idea, finding or method with a short, concrete example.
- Do not invent facts. Check the code or the official documentation, and say clearly what is not verified.
- Do not assume. If a requirement is unclear, ask.
- Ask before installing, downloading, removing or deleting anything.

## Commands

```
uv sync
uv run pytest
uv run pytest tests/unit/screening
uv run ruff check .
uv run ruff format .
```

Use `uv run python`, not `python`. To try the product without a GPU, use `scripts.fake_model_server` (see `README.md`).

## Code rules

- Keep it simple: standard solutions, no extra layers or dependencies without a clear need.
- No hardcoded values: options go in `config/settings.yaml`, secrets in `.env`.
- The product must not know which model it calls. Model names belong only in `deploy/model-server/`.
- `services/screening/domain/` holds the decision logic. HTTP, database and model calls go in `services/screening/adapters/`.
- Keep `prediction` first in `schema/model_answer.py`: P(drowsy) is read from that word.
- If the model or a service fails, return an error. Never answer "allow".
- Tests: short unit tests only, without network, Docker or a real model.
- Change dependencies with `uv add` or `uv remove`. Never edit `uv.lock` by hand.

## Privacy

- Never commit photos of people, also not as base64. Few-shot photos stay in the ignored `config/prompts/few_shot/images/` folder.
- Never log photos, keys or the model's answer text.

## Documentation

- When behaviour or options change, update the matching file in `docs/`.
- Record important decisions as a new short file in `docs/decision-log/`.
