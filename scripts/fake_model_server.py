"""Stands in for llama-server, to try the product without a GPU. It ignores the photo.

Run: uv run python -m scripts.fake_model_server --p-drowsy 0.64
"""

import argparse
import json
import math
from typing import Any

import uvicorn
from fastapi import FastAPI


def fake_completion(p_drowsy: float) -> dict[str, Any]:
    label = "drowsy" if p_drowsy >= 0.5 else "alert"
    details = {
        "eyes": "fake answer",
        "mouth": "fake answer",
        "head": "fake answer",
        "justification": "This answer comes from the fake model server.",
        "uncertainty": "none",
    }
    tokens = ['{"', "prediction", '":', ' "', label, '", ', json.dumps(details)[1:]]
    logprobs: list[dict[str, Any]] = [
        {"token": token, "logprob": 0.0, "top_logprobs": []} for token in tokens
    ]
    logprobs[4]["top_logprobs"] = [
        {"token": name, "logprob": math.log(max(p, 1e-9))}
        for name, p in (("drowsy", p_drowsy), ("alert", 1 - p_drowsy))
    ]
    message = {"role": "assistant", "content": "".join(tokens)}
    return {"choices": [{"index": 0, "message": message, "logprobs": {"content": logprobs}}]}


def create_app(p_drowsy: float) -> FastAPI:
    app = FastAPI(title="Fake model server")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/chat/completions")
    def complete() -> dict[str, Any]:
        return fake_completion(p_drowsy)

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p-drowsy", type=float, default=0.64, help="0 to 1; 0.5 or more: drowsy")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if not 0 <= args.p_drowsy <= 1:
        parser.error("--p-drowsy must be between 0 and 1")
    uvicorn.run(create_app(args.p_drowsy), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
