---
title: Deblur Techniques
page_type: concept
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 0.9
has_conflicts: false
cross_refs: ["Adaptive Deep Iris Feature Extractor (Shoji et al., 2024)", "Iris Recognition Challenges"]
---

Deblur techniques target the removal of out-of-focus blur in images. In iris recognition contexts, these methods share similar limitations as SR techniques:

1. **Computational Cost**: Additional deblurring networks increase processing requirements
2. **Fixed Parameter Requirements**: Most implementations operate under static assumptions that restrict adaptability to arbitrary resolution scenarios

The [[Adaptive Deep Iris Feature Extractor (Shoji et al., 2024)]] paper advances beyond these constraints by developing a unified architecture that inherently handles blur effects without requiring separate restoration stages.