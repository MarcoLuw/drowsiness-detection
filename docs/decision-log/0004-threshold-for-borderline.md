# 0004 - A threshold decides what is borderline

**Date:** 2026-12-30

**Context:** The model only answers alert or drowsy, but uncertain cases need a person.

**Decision:** An alert answer is allowed whatever its probability. A drowsy answer is denied when P(drowsy) reaches the threshold; below it, the supervisor decides. There is one threshold, because the product does not know which model it calls.

**Consequences:** An uncertain alert is not reviewed. The threshold must be tuned again when the model or the prompt changes (few-shot examples push the answers towards drowsy). 0.80 is a placeholder.
