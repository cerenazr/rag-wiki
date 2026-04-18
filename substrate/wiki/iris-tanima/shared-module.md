---
title: Shared Module
page_type: concept
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 0.85
has_conflicts: false
cross_refs: ["mixture-of-experts-moehardingating", "iris-tanima-model-architecture", "knowledge-distillation-training", "resolution-expert-modules"]
---

REMs çıkışına eklenen bu modül, farklı uzman modüllerin (HR/MR/LR) ürettiği özellik vektörlerinin tutarlılığı ve karşılaştırılabilirliği için görev alır. Özellikle MoE mimarisinin genel performansını artırır.

Common neural network layers connecting all REM outputs. Ensures different experts produce similar identity features. Ablation studies confirmed optimal performance when placed between blocks 2-3 of the network.