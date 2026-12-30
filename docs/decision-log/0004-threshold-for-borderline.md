# 0004 - A threshold decides what is borderline

**Date:** 2026-12-30

**Context:** The model only answers alert or drowsy, but uncertain cases need a person.

**Decision:** An alert answer is allowed whatever its probability. A drowsy answer is denied when P(drowsy) reaches the threshold; below it, the supervisor decides. Each model and prompt method has its own threshold, because few-shot examples push the answers towards drowsy.

**Consequences:** An uncertain alert is not reviewed. The thresholds must be tuned: 0.80 is a placeholder.
