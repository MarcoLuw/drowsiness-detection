from schema import CheckResult, ModelAnswer


def decide(answer: ModelAnswer, p_drowsy: float | None, threshold: float) -> CheckResult:
    """Alert is allowed whatever the probability. The threshold only applies to drowsy."""
    if answer.prediction == "alert":
        return CheckResult.ALLOW
    if p_drowsy is None:
        raise ValueError("a drowsy answer needs its probability")
    return CheckResult.DENY if p_drowsy >= threshold else CheckResult.BORDERLINE
