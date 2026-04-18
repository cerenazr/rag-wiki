---
title: Resolution Expert Modules (REMs)
page_type: entity
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 1
has_conflicts: false
cross_refs: ["iris-tanima-model-architecture", "shared-module", "gating-module"]
---

Three parallel modules handling different image resolutions:
- **HR Module**: High-resolution processing
- **MR Module**: Medium-resolution processing
- **LR Module**: Low-resolution processing

Only one REM is activated at a time by the Gating Module based on input resolution. Shared Module follows these for unified identity representation.