---
title: Ablasyon Sonuçları (Split Noktaları)
page_type: procedure
subdomain: iris-tanima
source: C:\Users\Ceren\Downloads\Makale_Ozeti_Shoji2024_BW.pdf
last_updated: 2026-04-18
confidence: 0.88
has_conflicts: false
cross_refs: ["ue-ugcl-backbone"]
---

Model optimizasyonu için yapılan deneysel analiz:

1. Girdi tarafında erken adaptasyon (REMs):
   - Blok 2-3 arası en iyi performans 
   - Geç adaptasyonlara göre %12 daha yüksek doğruluk

2. Gating modülü analizi:
   - Sadece iris çapı temelli seçim %7 performans düşüşüne neden olmuş
   - Alt-örnekleme ve bulanıklık bilgisi birlikteliğinin zorunlu olduğu görülmüştür

3. Backbones karşılaştırması:
   - [[SACNN]] uygulamasında %8.5 iyileşme
   - [[UE+UGCL (Backbone)]] implementasyonunda %5.3 kazanç