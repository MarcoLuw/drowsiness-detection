"""P(drowsy) from the word probabilities (logprobs) that llama.cpp returns with an answer."""

import math
import re
from collections.abc import Iterable
from typing import Any

LABELS = ("alert", "drowsy")
VALUE_START = re.compile(r'"prediction"\s*:\s*"')


def drowsy_probability(tokens: list[dict[str, Any]]) -> float | None:
    """P(drowsy) / (P(drowsy) + P(alert)), read where the prediction value starts.

    llama.cpp gives, for each token, the most likely alternatives. The two labels are compared at
    the token that starts the value, e.g. {"al": 0.27, "d": 0.63} -> 0.63 / 0.90 = 0.70.
    None when the answer has no prediction or no usable probabilities.
    """
    match = VALUE_START.search("".join(token["token"] for token in tokens))
    if match is None:
        return None
    position = 0
    for token in tokens:
        end = position + len(token["token"])
        if position <= match.end() < end:
            # The token can start before the value, e.g. ' "dr' starts with ' "'.
            before = token["token"][: match.end() - position]
            return _share_of_drowsy(token.get("top_logprobs") or [], before)
        position = end
    return None


def _share_of_drowsy(alternatives: Iterable[dict[str, Any]], before: str) -> float | None:
    totals = dict.fromkeys(LABELS, 0.0)
    for alternative in alternatives:
        if not alternative["token"].startswith(before):
            continue
        text = alternative["token"][len(before) :]
        for label in LABELS:
            if text and (label.startswith(text) or text.startswith(label)):
                totals[label] += math.exp(alternative["logprob"])
    total = sum(totals.values())
    return totals["drowsy"] / total if total else None
