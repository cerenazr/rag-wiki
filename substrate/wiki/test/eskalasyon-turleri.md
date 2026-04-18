---
title: Eskalasyon Türleri
page_type: concept
subdomain: test
source: substrate\raw\test.md
last_updated: 2026-04-18
confidence: 0.97
has_conflicts: false
cross_refs: ["Subdomain \u0130zolasyonu"]
writeback_source: human
status: confirmed
---
1. **Kapsam dışı**: Soru bu subdomaine ait değil.
2. **Belirsizlik**: Kaynaklardan güvenli cevap çıkmıyor.
3. **Kırmızı çizgi**: Kılavuz bu soruya cevap vermeyi yasaklıyor.

## Eskalasyon Kriterleri
**Q:** eskalasyon ne zaman devreye girer?
**A:** Confidence skoru schema'daki escalation_threshold değerinin (varsayılan 0.75) altına düştüğünde, soru kapsam dışı olduğunda veya kırmızı çizgi ihlali tespit edildiğinde eskale edilir.