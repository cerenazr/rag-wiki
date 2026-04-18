---
title: Dataset Preprocessing
page_type: procedure
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 0.92
has_conflicts: false
cross_refs: ["casia-iris-thousand", "casia-iris-lamp", "casia-iris-distance", "mmu2"]
---

Veri setleri şu adımlarla işlenmiştir:
1. Automatic iris localization ile merkez koordinat ve yarıçap belirlenir
2. Görüntüler 192×192 pixels’e ölçeklenir
3. Iris çapı 160 piksel hizalaması yapılır (rubber sheet normalization)
4. 64×512 piksel çıkış elde edilir
5. Bozunma simülasyonu için:
   - Gaussian bulanıklık (σ aralıkları: HR 0-1, MR 1-3, LR 3-5)
   - Alt-örnekleme (HR: 120-160 px, MR: 60-120 px, LR: 20-60 px)