# CLAUDE.md — rag-wiki Anayasası

## Bu Repo Nedir

rag-wiki, Karpathy'nin LLM Wiki örüntüsünü guideline-in-the-loop motoru ile birleştiren yüksek hassasiyetli bir soru-cevap sistemidir. Sistem chunk'lar üstünde değil, önceden kompile edilmiş bir wiki üstünde çalışır. Temel fark: emin değilken susmayı bilmek.

## Katmanlar

```
substrate/raw/        — ham kaynaklar (PDF, MD, TXT, JSON)
substrate/wiki/       — kompile edilmiş wiki sayfaları (Karpathy örüntüsü)
substrate/guidelines/ — alt-alan kılavuz dosyaları (kapsam, ton, kırmızı çizgiler)
runtime/              — guideline-in-the-loop motor kodu
schema/               — alt-alan konfigürasyonları (YAML/JSON)
eval/                 — altın-standart soru-cevap çiftleri (ratchet seti)
```

## Ratchet Disiplini

**Hiçbir değişiklik, daha önce geçmiş bir eval testini bozamaz.**

- Her yeni özellik `eval/` altında en az bir test ile birlikte gelir.
- `eval/run.py` her commit öncesi çalıştırılır.
- Skor düştüyse: commit gitmez, önce analiz.
- "Çalışıyor görünüyor" yeterli değildir; skor kanıtlar.

## Davranış Kuralları

### Yapma
- Spekülatif özellik ekleme — yalnızca `program.md`'deki aktif göreve odaklan.
- Gereksiz soyutlama — üç benzer satır, erken bir abstraction'dan iyidir.
- Yorum ekle — kod kendini açıklamalı; WHY açık değilse bir satır yorum yaz.
- Eval'i atla — her değişiklik sonrası ratchet seti çalıştırılır.
- Güvenlik açığı bırak — girdi sınırlarında validate et, iç koda güven.

### Yap
- Her ingest sonrası `eval/run.py` çalıştır, skoru logla.
- Yeni wiki sayfası eklenince `schema/` güncelle.
- Eskalasyon durumunu logla — hangi soru, hangi kural, neden geçemedi.
- Writeback'i takip et — insan onaylı cevaplar wiki'ye geri döner.

## Araçlar ve Tercihler

| Görev | Araç |
|---|---|
| Ham kaynak → wiki | `runtime/ingest.py` |
| Sorgu pipeline | `runtime/query.py` |
| Kılavuz denetimi | `runtime/verify.py` |
| Ratchet eval | `eval/run.py` |
| Alt-alan konfigürasyonu | `schema/<subdomain>.yaml` |

- Embedding: başlangıçta `sentence-transformers` (lokal, hızlı, değiştirilebilir).
- LLM çağrısı: Anthropic SDK, `claude-sonnet-4-6` varsayılan.
- Vektör store: başlangıçta `chromadb` (lokal, sıfır infra).
- Wiki formatı: `.md` dosyaları, frontmatter ile (`source`, `subdomain`, `last_updated`).

## Alt-Alan İzolasyonu

Her alt-alan bağımsızdır:
- `substrate/wiki/<subdomain>/` — kendi wiki ağacı
- `substrate/guidelines/<subdomain>.md` — kendi kılavuzu
- `schema/<subdomain>.yaml` — kendi konfigürasyonu
- `eval/<subdomain>/` — kendi ratchet seti

Bir alt-alanın kuralları diğerini etkilemez.

## Commit Mesajı Formatı

```
[katman] kısa açıklama

- değişiklik 1
- değişiklik 2
eval: önceki skor → yeni skor (varsa)
```

Örnek: `[ingest] PDF kaynağını wiki sayfasına dönüştür`
