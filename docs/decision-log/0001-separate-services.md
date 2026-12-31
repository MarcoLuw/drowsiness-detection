# 0001 - Separate services in one repository

**Date:** 2026-12-30

**Context:** The page, the check and the supervisor cases have different jobs and should be easy to change one by one.

**Decision:** Three parts, `ui`, `screening` and `supervisor`, in one repository. The model runs in a separate server, and the product does not know which model it is. Photo quality is a module of `screening`, because its own service would send every photo over the network twice.

**Consequences:** Each part can be updated alone. Shared code is limited to `schema/`, `config/`, `common/` and `loggers/`.
