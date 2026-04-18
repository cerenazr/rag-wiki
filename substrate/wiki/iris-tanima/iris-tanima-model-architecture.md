---
title: Iris-TanimA Model Architecture
page_type: concept
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 1
has_conflicts: false
cross_refs: ["iris-tanima-training-strategy", "resolution-expert-modules", "gating-module"]
---

Iris-TanimA is an iris recognition system using a three-part architecture:

1. **Base Classifier** (3-class classifier): ResNet50 backbone with 192×192 input resolution
2. **Resolution Expert Modules (REMs)**: Three parallel branches (High Resolution (HR), Medium (MR), Low Resolution (LR)) with only one activated via Gating Module
3. **Shared Module**: Common network layers connecting REM outputs to ensure consistent feature representation across experts. Ablation studies show optimal performance when split between blocks 2-3

The Gating Module selects between REMs using cross-entropy loss with random noisy inputs.