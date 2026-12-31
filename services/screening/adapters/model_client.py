import logging

import httpx

from config import Settings
from schema import ModelAnswer
from services.screening.adapters.probability import drowsy_probability
from services.screening.adapters.prompts import PromptBuilder
from services.screening.domain.ports import Classification, ModelUnavailableError

logger = logging.getLogger(__name__)

CHAT_ENDPOINT = "/v1/chat/completions"


class ModelClient:
    """Calls any model server that offers the OpenAI-style chat endpoint, with answers limited to a
    JSON schema and word probabilities (logprobs)."""

    def __init__(self, settings: Settings, prompts: PromptBuilder, http: httpx.Client) -> None:
        self._url = settings.model.url + CHAT_ENDPOINT
        self._model = settings.model
        self._prompts = prompts
        self._http = http
        key = settings.secrets.model_api_key
        self._headers = {"Authorization": f"Bearer {key.get_secret_value()}"} if key else {}

    def classify(self, jpeg: bytes) -> Classification:
        attempts = self._model.max_retries + 1
        for attempt in range(1, attempts + 1):
            try:
                return self._ask(jpeg)
            # ValueError covers invalid JSON and answers that do not match the schema.
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
                # The type only: the message could contain the model's answer.
                problem = type(error).__name__
                if attempt < attempts:
                    logger.warning("model failed (%s), attempt %d/%d", problem, attempt, attempts)
                else:
                    logger.error("model failed (%s), attempt %d/%d", problem, attempt, attempts)
        raise ModelUnavailableError

    def _ask(self, jpeg: bytes) -> Classification:
        body = {
            "messages": self._prompts.messages(jpeg),
            "temperature": self._model.temperature,
            "seed": self._model.seed,
            "max_tokens": self._model.max_tokens,
            "response_format": {"type": "json_object", "schema": ModelAnswer.model_json_schema()},
            "logprobs": True,
            "top_logprobs": self._model.top_logprobs,
        }
        response = self._http.post(
            self._url, json=body, headers=self._headers, timeout=self._model.timeout_seconds
        )
        choice = response.raise_for_status().json()["choices"][0]
        answer = ModelAnswer.model_validate_json(choice["message"]["content"])
        p_drowsy = drowsy_probability((choice.get("logprobs") or {}).get("content") or [])
        if answer.prediction == "drowsy" and p_drowsy is None:
            raise ValueError("no probability for a drowsy answer")
        return Classification(answer, p_drowsy)
