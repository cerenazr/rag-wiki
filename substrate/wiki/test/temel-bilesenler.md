---
title: Temel Bileşenler
page_type: concept
subdomain: test
source: substrate\raw\test.md
last_updated: 2026-04-18
confidence: 0.8
has_conflicts: false
cross_refs: ["Ingest Mod\u00fcl\u00fc", "Guideline-in-the-Loop Motoru", "Ratchet Eval"]
---

## Ingest Modülü
Ham kaynak dosyalarını (MD, TXT, PDF) alır ve wiki sayfalarına dönüştürür. Her sayfa frontmatter içerir: başlık, kaynak, subdomain, güven skoru.
## Guideline-in-the-Loop Motoru
Her üretilen cevap, subdomain kılavuz dosyasına karşı denetlenir. Denetimden geçemeyen cevaplar kullanıcıya gönderilmez; eskale edilir veya 'bilmiyorum' döner.
## Ratchet Eval
Sistem her değişiklikte altın-standart soru-cevap setine karşı test edilir. Önceki geçmiş bir test kırılamaz.