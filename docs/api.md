# API

Each service also has interactive documentation at `/docs`. Every endpoint except `/health` needs the `X-API-Key` header.

## Screening service (default port 8001)

| Endpoint | Request | Answer |
|---|---|---|
| `POST /checks` | Form with the file `photo` (JPEG or PNG) | `200` with the result |
| `GET /health` | | `200 {"status": "ok"}` |

```json
{
  "check_id": "c3727da2-f679-41aa-b20c-9176eaf405d4",
  "result": "borderline",
  "reason": null,
  "p_drowsy": 0.64,
  "threshold": 0.8,
  "observations": {
    "eyes": "partly closed",
    "mouth": "closed",
    "head": "upright",
    "justification": "The eyelids are low.",
    "uncertainty": "none"
  }
}
```

`result` is `allow`, `deny`, `borderline` or `retake`. A `retake` has a `reason`, such as `blur`.

## Supervisor service (default port 8002)

| Endpoint | Request | Answer |
|---|---|---|
| `POST /cases` | Form with `photo` and `data` (JSON) | `201`, or `200` if the case exists |
| `GET /cases?status=pending` | | `200` with a list, oldest first |
| `GET /cases/{check_id}` | | `200` |
| `GET /cases/{check_id}/photo` | | `200` with a JPEG |
| `POST /cases/{check_id}/decision` | `{"decision": "allow"}` or `"deny"` | `200` |
| `GET /health` | | `200 {"status": "ok"}` |

A case uses the `check_id` of its photo, so sending it twice does not create two cases.

## Errors

```json
{"error": {"code": "photo_too_large", "message": "The photo must be under 5 MB.", "check_id": null}}
```

| Status | Code |
|---|---|
| 401 | `unauthorized` |
| 404 | `case_not_found` (or its photo was deleted) |
| 409 | `already_decided` |
| 413 | `photo_too_large` |
| 415 | `unsupported_type` |
| 422 | `invalid_request` |
| 429 | `too_many_requests` |
| 500 | `internal_error` |
| 503 | `model_unavailable`, `supervisor_unavailable` |
