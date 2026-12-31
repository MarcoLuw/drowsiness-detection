# 0005 - Prebuilt llama.cpp

**Date:** 2026-12-31

**Context:** The model server must run on Linux with an NVIDIA GPU, without administrator rights, and on Windows.

**Decision:** Download a fixed llama.cpp release (CUDA on Linux, Vulkan on Windows) instead of building it. Setup and run are separate scripts, so starting the server never downloads anything.

**Consequences:** No compiler or CUDA toolkit is needed. The NVIDIA driver must support the CUDA version of the chosen build.
