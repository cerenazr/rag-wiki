# program.md — Aktif Odak

## Şu Anki Görev: Ingest Modülü

**Hedef:** Ham kaynak dosyasını (MD/PDF/TXT) alıp `substrate/wiki/` altına kompile edilmiş wiki sayfaları üretmek.

**Teslim kriteri:**
1. `runtime/ingest.py <source_file> --subdomain <name>` komutu çalışır.
2. Çıktı: `substrate/wiki/<subdomain>/<entity>.md` dosyaları, geçerli frontmatter ile.
3. `eval/run.py` çalıştırılır, skor baseline'dan düşmez (başlangıçta: N/A, ilk çalışma baseline'ı kurar).
4. Çelişkili bilgiler `CONFLICT:` etiketiyle işaretlenir, uydurulmaz.

## Başarı Metrikleri

| Metrik | Hedef | Nasıl Ölçülür |
|---|---|---|
| Kapsam | Ham kaynak içeriğinin ≥%90'ı wiki'ye yazılır | Satır/token karşılaştırması |
| Halüsinasyon | Ham kaynakta olmayan bir ifade wiki'ye girmez | Eval seti ile LLM-as-judge |
| Çelişki tespiti | Çelişen iki kaynak `CONFLICT:` ile işaretlenir | Eval seti sentetik çelişki örnekleri |
| Ratchet | Önceki eval testleri kırılmaz | `eval/run.py` çıktısı |

## Tamamlanan Görevler

- [x] `runtime/ingest.py` — ham kaynak → wiki sayfası (Groq + tool_use)
- [x] `runtime/index.py` — chromadb indexleme (all-MiniLM-L6-v2, lokal)
- [x] `runtime/verify.py` — guideline-in-the-loop denetim katmanı
- [x] `runtime/query.py` — retrieve → generate → verify → gate pipeline'ı
- [x] `eval/run.py` — ratchet baseline kuruldu

- [x] `eval/test/golden.json` — 10 altın-standart test vakası
- [x] `eval/judge.py` — LLM-as-judge (qwen/qwen3-32b)
- [x] `eval/run.py` — tam pipeline + ratchet baseline (10/10)
- [x] `runtime/_retry.py` — exponential backoff + TPD fail-fast + strip_think

- [x] `runtime/writeback.py` — human/system kaynaklı writeback, re-index, log
- [x] `runtime/query.py` pre-retrieval scope check — kapsam dışı sorular generate'e hiç girmez

- [x] `runtime/lint.py` — candidate sayfaları sıralar, uyarıları tespit eder (CONFLICT, düşük conf, kırık cross-ref), interaktif approve/reject/skip

## Sistem Tamamlandı

Tüm çekirdek modüller ayakta. Olası sonraki adımlar:
- `ui/` widget (embeddable soru-cevap arayüzü)
- `analytics/` eskale loglarından sinyal çıkarımı
- Çoklu subdomain desteği (schema/ altına yeni subdomain ekleme)

## Kararlar ve Gerekçeler

- **Lokal vektör store (chromadb):** İlk aşamada infra bağımlılığı sıfır tutmak için.
- **Markdown wiki formatı:** İnsan tarafından okunabilir, git-friendly, LLM ile kolayca işlenebilir.
- **Frontmatter zorunlu:** `source`, `subdomain`, `last_updated` — writeback için izlenebilirlik şart.
