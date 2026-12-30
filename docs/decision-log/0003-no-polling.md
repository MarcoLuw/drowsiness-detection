# 0003 - No polling

**Date:** 2026-12-30

**Context:** The gate must show the supervisor's decision, which comes later.

**Decision:** The gate and the supervisor are on the same page. A click by the supervisor redraws the page, so the gate shows the decision without asking repeatedly.

**Consequences:** Two browser windows do not update each other. If the supervisor gets a separate screen, add polling (Streamlit's `run_every`).
