# Architecture

```mermaid
flowchart LR
    UI["ui (Streamlit)<br>gate + supervisor"]
    SC["screening service (FastAPI)<br>quality, model call, decision"]
    SU["supervisor service (FastAPI)<br>borderline cases"]
    M["model server"]
    UI -- photo --> SC
    UI -- "cases, decision" --> SU
    SC -- "photo + prompt" --> M
    SC -- "borderline case" --> SU
```

| Part | Its only job |
|---|---|
| `ui` | Take the photo, show the result, let the supervisor decide |
| `services/screening` | Check the photo quality, ask the model, decide |
| `services/supervisor` | Keep the borderline cases and record the decision |
| Model server | Run the vision model. The product only knows its address and the request format, not which model it runs |

`ui`, `screening` and `supervisor` never import each other. They share `schema/`, `config/`, `common/` and `loggers/`.

## Decision flow

```mermaid
flowchart TD
    P[Photo] --> Q{Good quality?}
    Q -- no --> R[Retake: show the reason]
    Q -- yes --> M{Model's answer}
    M -- alert --> A[Allow]
    M -- drowsy --> T{"P(drowsy) >= threshold?"}
    T -- yes --> D[Deny]
    T -- no --> S[Supervisor decides]
```

- **P(drowsy)** is how sure the model is, read from its word probabilities (`logprobs`), not from a number it writes. Example: "drowsy" with 0.63 and "alert" with 0.27 gives 0.63 / 0.90 = 0.70.
- **After 3 bad photos in a row** (`ui.max_failed_attempts`), the page asks the user to start again.
- **A failure never allows anyone.** The model and the supervisor service are each tried twice, then the page shows "Technical problem, please see your supervisor."

## Inside the screening service

| Folder | Content |
|---|---|
| `routers/` | HTTP endpoints only |
| `domain/` | The decision logic, and `ports.py`: what it needs from the outside |
| `quality/` | One class per photo check |
| `adapters/` | The model, the supervisor service and the database |

The logic only knows the ports, so tests replace the model with a fake one.

## Logs

Each service writes to its own folder in `logs/`:

| File | Content |
|---|---|
| `<service>/<service>.log` | What the service did and why |
| `<service>/access.log` | One line per HTTP request (not for `ui`) |

Every line about a check has its `check_id`. Search for it to follow one photo through the services.
