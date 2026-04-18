---
title: Evaluation Results
page_type: concept
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 1
has_conflicts: false
cross_refs: ["equal-error-rate", "comparison-with-baselines"]
---

Performance measured using Equal Error Rate (EER):

| Method | CASIA-T | CASIA-L | CASIA-D | MMU2 |
|-------|--------|--------|--------|------|
| Res50-HR | 9.89% | 14.75% | 16.59% | 16.24% |
| Res50-LR | 6.49% | 10.80% | 12.05% | 11.24% |
| Iris-TanimA | **3.74%** | **8.91%** | **10.29%** | **9.68%** |

Key findings:
- Outperforms all baseline approaches
- Lowest EER across all datasets including in-distribution (CASIA-T) and out-of-distribution (CASIA-L, CASIA-D, MMU2) datasets
- Significantly improves upon standard ResNet50 variants

*Değerlendirme sonuçları / performans karşılaştırması / eşit hata oranı / EER değerleri*