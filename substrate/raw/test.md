# rag-wiki Test Kaynağı

## Sistem Tanımı

rag-wiki, ham dokümanları önceden kompile edilmiş bir wiki yapısına dönüştüren yüksek hassasiyetli bir soru-cevap sistemidir. Chunk tabanlı RAG sistemlerinin aksine, sorgular wiki sayfaları üzerinde çalışır.

## Temel Bileşenler

### Ingest Modülü
Ham kaynak dosyalarını (MD, TXT, PDF) alır ve wiki sayfalarına dönüştürür. Her sayfa frontmatter içerir: başlık, kaynak, subdomain, güven skoru.

### Guideline-in-the-Loop Motoru
Her üretilen cevap, subdomain kılavuz dosyasına karşı denetlenir. Denetimden geçemeyen cevaplar kullanıcıya gönderilmez; eskale edilir veya "bilmiyorum" döner.

### Ratchet Eval
Sistem her değişiklikte altın-standart soru-cevap setine karşı test edilir. Önceki geçmiş bir test kırılamaz.

## Subdomain İzolasyonu

Her subdomain bağımsızdır:
- Kendi wiki ağacı
- Kendi kılavuz dosyası
- Kendi eval seti
- Kendi eskalasyon eşiği

Bir subdomaindeki değişiklik diğerini etkilemez.

## Eskalasyon Türleri

1. **Kapsam dışı**: Soru bu subdomaine ait değil.
2. **Belirsizlik**: Kaynaklardan güvenli cevap çıkmıyor.
3. **Kırmızı çizgi**: Kılavuz bu soruya cevap vermeyi yasaklıyor.

## Writeback Döngüsü

İnsan tarafından onaylanan cevaplar wiki'ye geri yazılır. Aynı soru ikinci kez geldiğinde sistem artık doğrudan cevap verebilir. Writeback olmadan sistem birikmez.
