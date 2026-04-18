rag-wiki 

orchestrator/super: birden fazla rag-wiki varsa, bu rag patron/super rolu ustlenir. Tek rag durumunda patronun belirtilmesine gerek yoktur. Birden fazla rag varsa, organizasyonlardaki birim yoneticileri gibi bir yapi oturtulabilir. 

core*: generic 

config:  

context/system prompt: “seninle istabot (...) icerisinde yer alan project (...) icin rag-wiki ..” 

ui/widget: generic/FAB 

config: design.md, callback 

analytics: rag-wiki ye sorulan sorular, yanitlanamayanlar vs 

Dar alanlı, yüksek hassasiyetli, kılavuz-döngülü (guideline-in-loop) soru cevaplama için bir örüntü. Wiki üstünde çalışır, chunk'lar üstünde değil. 

Bu bir idea file'dır. Kendi LLM ajanına (Claude Code, Codex, OpenCode veya benzeri) kopyala-yapıştır olarak verilmek üzere tasarlanmıştır. Amacı belirli bir uygulamayı değil, yüksek seviyede örüntüyü iletmektir. Spesifikleri sen ve ajanın birlikte, kendi alanına göre inşa edeceksiniz. 

Çekirdek fikir 

Çoğu RAG sistemi şöyle çalışır: bir sürü dokümanı bir vektör veritabanına atarsın, sorgu geldiğinde en yakın chunk'ları getirirsin, bu chunk'ları bir LLM'e bağlam olarak verirsin, LLM bir cevap üretir. Her yeni sorgu, bu zinciri sıfırdan çalıştırır. Zincirin her adımı sessiz bir başarısızlık noktasıdır: yanlış chunk getirildiğinde kimse bilmez, getirilen chunk'lar çelişince LLM ortalama alır, alan dışına çıkıldığında model kendi bilgisinden uydurur, yanlış bir cevap kullanıcıya gider ve bir daha geri gelmez. 

Bu örüntü sağlık, hukuk, uyumluluk, eğitim ve ürün destek gibi yanlış cevabın maliyeti yüksek olduğu alanlarda yetmez. "Büyük ölçüde doğru" yeterli değildir; "açıkça yanlış olmadığını bildiğimden emin olan cevap" gerekir. 

Buradaki fikir iki değişikliğe dayanır. 

Birincisi: sistem ham chunk'lar üstünde değil, önceden kompile edilmiş bir wiki üstünde çalışır. Wiki, ham kaynakların LLM tarafından derlenmiş, çapraz referanslanmış, çelişkileri işaretlenmiş halidir — Karpathy'nin LLM Wiki örüntüsünün ürettiği yapı. Sorgu geldiğinde sistem yüz farklı chunk'ı sıralayıp toparlamaz; zaten sentezlenmiş, kaynağı bilinen, bakımdaki sayfaları okur. Retrieval hâlâ vardır ama iş daha kolaydır, çünkü retrieval katmanının önündeki doküman zaten distile edilmiştir. 

İkincisi: üretim katmanı bir guideline-in-the-loop motorudur. Her cevap, üretildikten sonra alan kurallarına karşı denetlenir. Bu cevap kapsam içinde mi? Tonu doğru mu? Halüsinasyon içeriyor mu? Güvenli mi? Eşiği geçti mi? Geçmediyse cevap gitmez — insana eskale edilir (kuzen human-in-loop-agent a yonlendirilir veya onunla birlikte calisir) veya fallback olarak dürüst bir "bilmiyorum" döner. Bu, "retrieve + generate" değil, "retrieve + generate + verify + gate"dir. 

Anahtar fark budur: jenerik RAG emin değilken de cevap verir (NotebookLM gibi RAG lar sources da cevabi yoksa bilmiyorum der), rag-wiki emin değilken susmayı ve bir insana haber vermeyi bilen bir sistemdir. 

Bu iki değişiklik, jenerik bir chatbot yerine alan-kısıtlı, güvenilir, ölçülebilir bir asistan üretir. Doğru cevabın %95'i ve yanlış cevabın %5'i ile çalışan bir sistem, sağlık alanında kullanılamaz; doğru cevabın %80'i ve "bilmiyorum"un %20'si ile çalışan bir sistem kullanılabilir. Hedef, model zekâsı değildir; bilerek çekilme disiplinidir. 

Dar alan prensibi 

rag-wiki has_many rag-wiki: yani bir rag-wiki, alt/nested rag-wiki barindirabilir. “is-a” veya “has-a” seklinde iliskilendirilebilir. Gerektiginde bir firmanin organizasyonun semasindaki bir bir birimin vertical brain memory si gibi degerlendirmekte mumkun olabilirken, bagimsiz bir yapi/semada esnek bir sekilde sunulabilmelidir. 

Tek bir büyük RAG her şeyi cevaplamaya çalışmaz. Sistem, açıkça tanımlanmış alt-alanlara (subdomain) ayrılır. Her alt-alan kendi bütünlüğüne sahiptir: 

kendi wiki ağacı, 

kendi kılavuz dosyası (tonlama, kapsam, kırmızı çizgiler, tipik refüz örüntüleri), 

kendi değerlendirme veri seti, 

kendi eskalasyon kuralları. 

Diş hekimliği akademik asistanı ile bir istatistik analiz asistanı aynı sistemin içinde yaşayabilir, ama birbirine karışmaz. Diş alt-alanındaki kurallar istatistik cevaplarını şekillendirmez; istatistikteki bir güncelleme diş alt-alanını bozmaz. Alan değişince, kurallar, ton, eşikler — hepsi değişir. Kullanıcı veya bağlam hangi alt-alanda olduğunu belirler; sistem "hangi alandayım" sorusuna sessizce değil açıkça cevap verir. 

Bu ayrım, üzerinde en çok ihmal edilen yerdir. Tek bir "genel" RAG kural setiyle çalışan sistemler, büyüdükçe tutarsızlaşır: bir alt-alan için makul olan bir ton, diğerinde felaket olur. Alt-alan izolasyonu, sistemin büyüdükçe bozulmamasının tek garantisidir. 

Mimari 

Üç katman vardır. 

Substrate — wiki, kılavuz, değerlendirme seti. Alt-alanın bilgi temeli. Wiki, Karpathy örüntüsüyle kompile edilmiş markdown ağacıdır: entity sayfaları, kavram sayfaları, prosedür sayfaları, aralarında çapraz referanslar. Kılavuz dosyası (llms.txt veya benzeri) neyin cevaplanabileceğini, nasıl cevaplanacağını, hangi tonun kabul edilebilir olduğunu, hangi soruların asla cevaplanmayacağını söyler. Değerlendirme seti, sistemin doğrulanacağı altın-standart soru-cevap çiftleridir — bir sonraki bölümde buna dönülecek. Bu üçü birlikte alt-alanın kontratıdır. Biri olmadan diğer ikisi eksiktir. 

Runtime — guideline-in-the-loop motoru. Sorguyu alan, doğru alt-alana yönlendiren, wiki'den ilgili sayfaları seçen, taslak cevabı üreten, cevabı kılavuza karşı denetleyen, eşiğin altında ise eskale eden, eşiğin üstünde ise kaynaklarıyla birlikte sunan katman. Bu katman "bir LLM çağrısı" değildir; birden fazla adımlı bir ince pipeline'dır ve her adımın kendi sorumluluğu vardır. Retrieval hata yaparsa generation onu kurtaramaz; generation hata yaparsa verification onu yakalamalıdır; verification hata yaparsa eskalasyon onu kurtarmalıdır. Katmanlı savunma pahalı değildir çünkü her katman ucuzdur ve hızlıdır. 

Schema — alt-alan konfigürasyonu. Hangi wiki yolları hangi alt-alana ait, kılavuz dosyası nerede, eskalasyon eşiği ne, cevap formatı nasıl, kaynak atıfları nasıl gösterilecek, widget hangi üründe hangi temayla görünecek. Bu katman sen ve LLM tarafından zamanla birlikte evrilir. İlk versiyonunda mükemmel olması beklenmez — her gerçek eskalasyondan, her yanlış cevaptan, her tatmin edici cevaptan schema öğrenir. 

Operasyonlar 

Sorgu — ana operasyon. Kullanıcı soru sorar. Runtime önce alt-alan sınıflandırması yapar: bu soru hangi kontratın altına düşüyor, yoksa hiçbirinin altına düşmüyor mu? Düşmüyorsa kibarca kapsam dışı der. Düşüyorsa, o alt-alanın wiki ağacından ilgili sayfaları getirir. Sayfalar taslak cevabı üretmek için LLM'e verilir. Taslak cevap kılavuza karşı denetlenir: kapsam içinde mi, halüsinasyon var mı, tonlama doğru mu, kaynakları doğruluyor mu, ret gerektiren bir sınır aşıldı mı. Denetimden geçerse cevap kaynaklarıyla birlikte dönülür; geçmezse eskalasyon devreye girer. 

Eskalasyon — başarısızlık değil, özellik. Sistem bilmediğinde bunu söylemelidir, uydurmamalıdır. Eskalasyonun üç biçimi vardır: (1) kapsam dışı refüz — soru bu alt-alana ait değil, sistem kibarca reddeder; (2) belirsizlik refüzü — soru alana ait ama kaynaklardan güvenli cevap çıkmıyor, sistem "emin değilim" der ve insana bildirir; (3) kırmızı çizgi refüzü — kılavuz bu soruya cevap vermeyi yasaklıyor (ör. tıbbi teşhis, hukuki tavsiye), sistem reddeder ve neden reddettiğini söyler. Üç biçim de başarısızlık değil, kontratın çalıştığının işaretidir. Eskalasyonun gittiği insan, ilgili uzmandır (analizör, klinisyen, destek ajanı), ve onun cevabı sisteme geri yazılır. 

Writeback — döngünün kapanması. İnsan tarafından verilmiş tatmin edici bir cevap wiki'ye geri yazılır: doğru alt-alanın altına, doğru kavram sayfasına eklenir veya yeni bir sayfa olarak açılır. Aynı sorunun ikinci kez gelmesi durumunda sistem artık cevap verebilir. LLM tarafından üretilmiş ve kullanıcı tarafından olumlu işaretlenmiş cevaplar da — daha düşük güvenle — wiki'ye "aday cevap" olarak eklenebilir ve periyodik lint pass'inde bir insan tarafından onaylanarak kalıcı hale gelir. Writeback olmadan sistem birikmez; birikmediği sürece her yeni kullanıcı sıfırdan başlar ve ilerleme olmaz. 

Değerlendirme — sürekli ratchet. Her alt-alanın bir değerlendirme seti vardır: altın-standart soru-cevap çiftleri, uzman tarafından yazılmış. Sistem her değişikliğe bu sete karşı test edilir. Kural basittir: hiçbir değişiklik daha önce geçmiş bir testi bozamaz. Yeni yetenek eklenebilir, eski yetenek gerileyemez. Bu ratchet disiplini, sistemin büyüdükçe güvenilirliğinin kendi kendine düşmesini engeller — RAG sistemlerinin sessizce çürümesinin en yaygın sebebi, yeni eklentilerin eski cevapları bozmasını kimsenin fark etmemesidir. Ratchet set, eski cevapların her değişiklikten sonra hâlâ geldiğinin kanıtıdır. 

Alternatif olarak core config uzerinden raw a yeni resource eklenmesi veya var olanlarin guncellenmesi (CRUD islemleri) icin callback imkani saglanacaktir. 

Ingest. Wiki'ye yeni ham kaynak geldiğinde (yeni bir kılavuz dokümanı, güncellenmiş politika, yeni bir analiz raporu), Karpathy örüntüsüyle kompile edilir. Ama rag-wiki'ye özgü bir eklenti vardır: yeni içerik ingest edildikten sonra değerlendirme seti otomatik olarak tekrar çalıştırılır, ve içerik değişikliğinin cevap kalitesini iyileştirip iyileştirmediği ölçülür. İyileştirdiyse kabul; kötüleştirdiyse insan incelemesi. 

tour-agent ve demo-wiki ile ilişki 

rag-wiki yalnız başına çalışabilir ve çalışmalıdır; kendi embeddable widget'ıyla herhangi bir ürüne düşer ve alt-alan temelli soru cevaplama sunar. Ama daha geniş bir sistemde yerleşince birikim etkisi katlanır. 

studio-agent ile baglantisi, rag-wiki nin core query arayuzu kullanilarak, elde olan sentezlenmis bilgi temelinde artifact uretimi icin istek atilir. rag-wiki, referans destekli (yani raw icerik) response uretir (eger cevap yoksa `bilmiyorum, no response` gibi bir cevap dondurur) 

demo-wiki ile bağlantı substrate seviyesindedir. demo-wiki, ürün bilgisi, persona bilgisi ve müşteri bilgisi üreten bir derleyicidir. rag-wiki bu derlemenin üstünde okuma yapar. Aynı wiki hem demo üretimini besler hem sorgu cevaplamayı besler — iki kat kazanç. demo-wiki bir turu render ederken kaynak olarak hangi wiki sayfalarını kullandıysa, o turun içinde kullanıcı soru sorduğunda rag-wiki aynı sayfalardan başlar. Kullanıcı "bu adımda neden bunu yapmalıyım" diye sorduğunda, rag-wiki turun hangi pitch dosyasından çıktığını bilir ve ona göre cevaplar. 

tour-agent ile bağlantı runtime seviyesindedir. tour-agent bir turu oynatırken kullanıcı durur ve soru sorar — "bu grafiğin anlamı ne", "bu butonu niye burada". tour-agent bu soruyu rag-wiki'ye iletir. rag-wiki o anki alt-alanı bilir (hangi müşteri, hangi ürün sayfası), kendi kılavuzunu uygular, cevabını kaynaklarıyla birlikte döner. Cevap tatmin ediciyse tur devam eder; eskalasyon gerekiyorsa tur pause eder, insan ping'lenir, cevap gelince devam edilir. tour-agent kılavuzlu soru cevaplama motoru yazmaz; rag-wiki'yi çağırır. 

analytics geri beslemesi. tour-agent-analytics, rag-wiki'nin hangi sorularda tatmin edici cevap verdiğini ve hangilerinde eskalasyona düştüğünü görür. Sık eskale olan soru, wiki'de yazılmamış bir sayfanın işaretidir. Sık sorulup sık cevaplanan bir soru, rag-wiki'nin writeback'inin değer ürettiğinin kanıtıdır. Bu sinyaller schema'nın evriminin yakıtıdır. 

Üç sistem — tour-agent, demo-wiki, rag-wiki — bir döngü kurar. Wiki derlenir, tur oynar, soru gelir, cevaplanır, cevap wiki'ye döner, bir sonraki tur biraz daha zengin olur. Hiçbiri diğerini gerektirmez ama bir araya geldiklerinde ürettikleri birikim tek başlarına üretebileceklerinden çok daha fazladır. 

Neden işe yarar 

Jenerik RAG, güven sınırını çizmediği için dar alanlarda başarısız olur. "En yakın beş chunk'ı çek ve cevap üret" motoru, "bu cevap alandan geliyor mu, güvenli mi, söyleyebilir miyim" sorusunu sormaz. Sonuç, sessiz halüsinasyondur: cevap çoğu zaman doğru görünür, ama ne zaman yanlış olduğu bilinmez. Bu belirsizlik, yüksek risk alanlarında sistemin kullanılamaz olması anlamına gelir. 

rag-wiki bu soruyu sistemin orta noktasına koyar. Her cevap, kılavuza karşı denetimden geçmek zorundadır. Geçemezse cevap gitmez; eskale olur. Ratchet seti, sistemin zamanla kötüleşmemesini garanti eder. Alt-alan izolasyonu, bir alandaki değişikliğin diğerini bozmamasını sağlar. Writeback, insanın her müdahalesini sistemin kalıcı zenginliğine dönüştürür. 

Bu dört şey — guideline-in-the-loop, ratchet eval, subdomain disiplin, writeback — bir araya geldiğinde sistem iki özelliğe birden sahip olur: jenerik bir chatbot'tan daha güvenilirdir, ve zamanla kendi iyileşmesine sahiptir. Bu ikisi birlikte, yüksek riskli alanlarda uygulanabilir tek örüntüdür. 

Burada anlatılan şey, bu iki özelliği mümkün kılan minimal yapıdır. 

Not 

Bu doküman kasıtlı olarak soyuttur. Hangi vektör indeksi, hangi re-ranker, kılavuz dosyasının tam şeması, eskalasyon UI'ı, widget embed API'si, ratchet veri seti formatı — hepsi alt-alana, müşteriye ve altyapı tercihlerine bağlıdır. rag-wiki'nin mevcut paket mimarisi (subdomain, adapters, ingestion, bot, widget, evaluation) bu soyut örüntünün bir somutlaştırmasıdır; tek somutlaştırma değildir. 

Bu dokümanı LLM ajanına ver, mevcut repo state'ini okumasını iste, ve birlikte bir sonraki küçük, kılavuzlu iyileştirmeyi seçin. "Daha akıllı cevaplar" hedefi değildir; daha disiplinli çekilmeler ve daha temiz writeback'ler hedefidir. İyileştirme bu iki metrikten gelirse sistem yolundadır. 
