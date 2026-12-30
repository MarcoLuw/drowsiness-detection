import json
import math

import httpx
import pytest

from config import Settings
from config.config import ROOT, PromptMethod
from scripts.fake_model_server import fake_completion
from services.screening.adapters.llama_client import LlamaClient
from services.screening.adapters.probability import drowsy_probability
from services.screening.adapters.prompts import PromptBuilder
from services.screening.domain.ports import ModelUnavailableError


@pytest.fixture
def ask(jpeg):
    """Classify a photo with a model server that gives these answers in turn."""

    def run(*answers: httpx.Response):
        settings = Settings()
        prompts = PromptBuilder(
            ROOT / "config" / "prompts", PromptMethod.ZERO_SHOT, settings.quality
        )
        remaining = iter(answers)
        http = httpx.Client(transport=httpx.MockTransport(lambda _: next(remaining)))
        return LlamaClient(settings, prompts, http).classify(jpeg)

    return run


def test_probability_adds_up_word_pieces_and_ignores_other_words():
    def token(text, **alternatives):
        top = [{"token": t, "logprob": math.log(p)} for t, p in alternatives.items()]
        return {"token": text, "top_logprobs": top}

    tokens = [token('{"prediction": "'), token("d", d=0.5, drowsy=0.1, al=0.2, maybe=0.2)]

    assert drowsy_probability(tokens) == pytest.approx(0.6 / 0.8)


def test_model_is_asked_again_after_one_failure(ask):
    answer = ask(httpx.Response(500), httpx.Response(200, json=fake_completion(0.64)))

    assert answer.answer.prediction == "drowsy"
    assert answer.p_drowsy == pytest.approx(0.64)


def test_invalid_answers_make_the_model_unavailable(ask):
    invalid = {"choices": [{"message": {"content": json.dumps({"prediction": "sleepy"})}}]}

    with pytest.raises(ModelUnavailableError):
        ask(httpx.Response(200, json=invalid), httpx.Response(200, json=invalid))


def test_few_shot_puts_the_examples_before_the_photo(tmp_path, jpeg, drowsy_answer):
    folder = tmp_path / "few_shot"
    (folder / "images").mkdir(parents=True)
    (folder / "images" / "01.jpg").write_bytes(jpeg)
    (folder / "system.md").write_text("Rules")
    (folder / "user.md").write_text("{{examples}}Photo: {{photo}} Alert or drowsy?")
    example = {"photo": "01.jpg", "answer": drowsy_answer.model_dump()}
    (folder / "examples.json").write_text(json.dumps([example]))

    builder = PromptBuilder(tmp_path, PromptMethod.FEW_SHOT, Settings().quality)
    content = builder.messages(jpeg)[1]["content"]

    assert [part["type"] for part in content] == ["text", "image_url", "text", "image_url", "text"]
    assert content[2]["text"].endswith("Photo: ")
