---
title: Training Strategy
page_type: procedure
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 1
has_conflicts: false
cross_refs: ["arcface-loss", "reconstruction-loss"]
---

Two-phase training process:

**Phase 1 (HR & Shared Training)**:
- Train on high-quality HR images
- ArcFace loss (scale=30, margin=0.45) with SGD
- lr=0.1, 30k iterations

**Phase 2 (LR Module Training)**:
1. Freeze HR and Shared parameters
2. Train MR/LR modules with four loss combinations:
   - ArcFace (class compactness/discrimination)
   - Reconstruction Loss (feature map L2 distance)
   - Cosine Metric Loss (cosine similarity)
   - Magnitude Loss (L2 norm distance between HR/LR features)

**Gating Module Training**:
- After expert training
- Cross-entropy loss with noisy inputs
- SGD with lr=0.001, 40k iterations

*Eğitim stratejisi / eğitim aşamaları / fazlar / faz 1 faz 2 / kayıp fonksiyonları*