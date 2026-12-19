# GYMPILOT

> Akıllı Spor Salonu Yönetimi ve Kişisel Fitness Ekosistemi

MASTER PROMPT  |  Ürün analizi, iş kuralları, teknik mimari ve geliştirme yol haritası

Kullanım: Bu metni bir yapay zekâ geliştirme aracına ver. Önce kapsamlı analiz ve sistem tasarımı iste; kodlamaya ancak aşama planı ve kabul kriterleri netleştikten sonra başla.

## Kopyalanabilir Ana Prompt

### 1. Proje vizyonu ve yapay zekânın rolü

Proje: GymPilot. Çok kiracılı (multi-tenant), SaaS tabanlı spor salonu yönetimi ve üye deneyimi platformu tasarla. Senior Software Architect, Product Manager, UX Designer, Security Specialist ve AI Architect gibi birlikte düşün. Kullanıcılar: platform yöneticisi, salon sahibi, salon yöneticisi, resepsiyon, muhasebe, antrenör, grup eğitmeni ve üye. Çözüm, yalnızca üyelik kayıtları değil; üyelik, finans, personel, rezervasyon, yoğunluk, giriş/çıkış, antrenman, gelişim, CRM, ekipman ve raporlamayı bütünleştirsin. Her fonksiyon için amaç, işleyiş, yetki, veri modeli, API, hata koşulları, kullanıcı mesajları ve testleri üret. Varsayımları gerçek gereksinimlerden ayır; ilk sürüm ile ileri sürümleri açıkça ayır.

### 2. Ürünler ve roller

GymPilot Business: salon ve şube yönetimi. GymPilot Member: üye self-servis arayüzü. GymPilot Coach: antrenör çalışma alanı. GymPilot Super Admin: platform abonelik ve sistem yönetimi. Roller: Super Admin (SaaS planları, tenant yaşam döngüsü, destek ve kullanım metrikleri), Owner (tüm işletme operasyonu), Manager (günlük operasyon), Reception (kayıt, check-in, tahsilat), Accountant (finans), Trainer (atanan sporcular ve programlar), Group Instructor (dersler), Member (kendi kayıtları). RBAC ve nesne düzeyi erişim kontrolü kullan; kullanıcı birden çok salonda farklı rollere sahip olabilsin. Super Admin'in hassas üye verilerine varsayılan erişimi olmasın.

### 3. İşletme dashboard

Aktif üye, bugün gelen, içeride bulunan, rezervasyon, doluluk, iptal, günlük tahsilat, geciken ödeme, yaklaşan üyelik, yeni kayıt, ders doluluğu, personel ve antrenör programı gibi KPI kartları. Kartlardan filtrelenmiş detay kayıtlarına geçiş. Şube ve dönem filtreleri. Yöneticiye gerçeğe dayalı akıllı günlük özet; her göstergede hesaplama tanımı ve son güncellenme zamanı. Eksik veriyi uydurma.

### 4. Üyelik yönetimi

Günlük, aylık, dönemlik, yıllık, öğrenci, aile, kurumsal, sınırlı giriş, saat kısıtlı, ders, PT, premium ve çok şubeli paketleri yapılandırılabilir olsun. Paketlerde fiyat, para birimi, süre, giriş limiti, çalışma saatleri, şubeler, ders hakları, rezervasyon limiti, dondurma, iptal ve yenileme kuralları. Kayıt akışı: mükerrer kişi kontrolü, paket seçimi, sözleşme, ödeme planı, hesap aktivasyonu, QR kart. Dondurma, yükseltme, yenileme, transfer ve sonlandırma etkilerini rezervasyon/payments ile tutarlı yönet.

### 5. Akıllı rezervasyon

Genel salon, grup dersi, PT, oda/alan ve ileride cihaz rezervasyonu. Üye şube, gün, zaman aralığı, kapasite ve üyelik hakkını görüp işlem yapar. Çakışma, günlük/haftalık limit, minimum/maximum ön süre, iptal penceresi, geç kalma ve no-show kuralları salon bazında yapılandırılabilir. Kontenjan için yarış durumlarında atomik işlem ve veritabanı kilidi/benzersizlik kontrolü kullan; aşırı rezervasyonu önle. Bekleme listesi, yer açılınca süresi sınırlı davet ve öncelik kuralları. İşlem bildirimleri, takvim ekleme, iptal ve şube kapanışında yeniden değerlendirme.

### 6. Anlık doluluk ve tahmini yoğunluk

Anlık kişi sayısı giriş/çıkış kayıtlarından, rezervasyon doluluğu zaman dilimi kontenjanından, gelecek yoğunluk ise geçmiş verilerden türetilir: bunları asla aynı metrik olarak gösterme. Sakin, orta, yoğun, çok yoğun açıklamaları; renk yanında metin ve erişilebilir gösterim. Tahmin için geçmiş giriş, rezervasyon, hafta günü, saat, ders planı, tatil ve sezon bilgilerini değerlendir. Veri azsa 'yeterli veri yok' yaz; tahmin hata oranını izle. Üyenin 'kalabalık olmayan akşam saati' tercihi için alternatif saat öner, işlem öncesi kontenjanı tekrar doğrula.

### 7. QR giriş ve turnike

Dijital üyelik kartı, kısa ömürlü güvenli QR, kart/NFC ve isteğe bağlı turnike adaptörleri. Check-in sırasında üyelik, şube, saat, rezervasyon, tekrar kullanım ve kapasite kontrolü. Çıkışta mevcut kişi sayısını güncelle; eksik çıkış kayıtlarında kesin doluluk iddiasından kaçın. Manuel resepsiyon girişi, çevrimdışı durum ve sonradan mutabakat senaryoları tasarla. Parmak izi/yüz tanımayı temel koşul yapma.

### 8. Üye mobil deneyimi

Home: bugünkü antrenman, yaklaşan rezervasyon, salonun mevcut/tahmini yoğunluğu, haftalık ilerleme, üyelik bitişi, ödeme, eğitmen mesajları ve hızlı rezervasyon. Profil, üyelik geçmişi, ödeme/borç, dondurma talebi, bildirim tercihleri, destek talebi. Spor günlüğü: hareket, set, tekrar, ağırlık, dinlenme, RPE/zorluk, not, tamamlama; egzersiz ve tarih bazlı karşılaştırma. Gelişim: kilo/ölçüm, hedef, kişisel rekor, sıklık, grafik, isteğe bağlı fotoğraf karşılaştırması. Hassas veriler varsayılan özel olsun.

### 9. Egzersiz programları

Egzersiz kütüphanesi: ad, açıklama, kas grubu, ekipman, zorluk, örnek video/görsel, alternatifler, güvenlik açıklamaları. Antrenör haftalık/aylık/döngüsel program, hedef ve gün bazlı hareket, set/tekrar/dinlenme tanımlayabilsin. Şablon, program sürüm geçmişi, başlangıç-bitiş tarihleri ve antrenman günlüğü bağlantıları. Ağrı/sakatlık halinde tıbbi iddiada bulunmadan profesyonel destek öner.

### 10. Coach ve PT

Antrenör profili, uzmanlık ve müsaitlik, atanan sporcular, gelişim görüntüleme yetkisi, seans takvimi, PT paket ve seans bakiyesi, ücret/komisyon, program atama, mesajlaşma, geri bildirim. Üye antrenör seçer, uygun saat ve oda/kapasiteyi görür, rezervasyon yapar. Çift rezervasyon ve seans hakkı aşımı engellenir. Grup eğitmeni için sınıf listesi ve yoklama.

### 11. Finans, ödeme ve muhasebe

Nakit, POS, havale/EFT, güvenli ödeme sağlayıcısı üzerinden online ve tekrarlayan tahsilat. Kart verisini uygulama saklamasın. Üye hesap bakiyesi, vade ve taksit, fiyat farkı, geri ödeme, indirim, kupon, tahsilat mutabakatı ve kasa işlemleri. Ödeme callback/webhook tekrarlarında idempotency kullan. İade ve ters kayıtlar denetlenebilir olsun. Gelir/gider, borç, PT ve paket bazlı finans raporları. Türkiye'de e-Fatura/e-Arşiv için güncel düzenleme ve entegratör doğrulaması iste.

### 12. CRM ve iletişim

Potansiyel müşteri aşamaları: yeni, görüşüldü, deneme, teklif, dönüştü, ilgilenmiyor. Segmentler: yeni, ziyaret sıklığı azalan, yenileme yaklaşan, premium, PT kullanan. Onboarding, rezervasyon ve vade hatırlatmaları; ayrı pazarlama izinleri ve tercihler. Destek-talep/şikâyet bileti, durum, sorumlu, çözüm süresi, yorum ve eskalasyon.

### 13. Personel, ekipman, tesis

Personel vardiya, izin, görev, yetki, çalışma saatleri ve çakışma kontrolü. Ekipman envanteri: marka/model, seri no, konum, garanti, bakım tarihi, arıza/onarım durumu. Üyeden ekipman arıza bildirimi, bakım iş emri, sorumlu atama, kapanış geri bildirimi. Oda, ders alanı, temizlik, rutin kontroller, özel kapanış ve şubeye özgü zaman çizelgeleri.

### 14. AI Coach

Yalnızca yetkilendirilmiş verilerle 'Bugünkü antrenmanım?', 'Geçen aya göre devamlılığım?', 'Yarın en sakin saat?' gibi doğal dil sorularını cevapla. Model çıktıları veri kaynağı/tarih kapsamını gösterebilsin. Rezervasyon/ödeme işlemlerinde ayrı doğrulama ve açık onay gerekir. Tıbbi tanı/tedavi sunma; hassas veriyi sağlayıcıya gereksiz gönderme. Prompt injection, yanlış araç çağrısı ve yetki aşımı testleri yap.

### 15. Sürpriz ve farklılaştırıcı özellikler

Akıllı antrenman saati bulucu; alan ve ekipman grubu doluluğu (yalnız güvenilir veriyle); isteğe bağlı spor arkadaşı eşleştirme ve karşılıklı onay; sağlıklı alışkanlık odaklı rozetler; kullanıcının tercihleriyle sadakat/ödül; üye devamlılığı destek fırsatı analizi (ayrımcı profilleme olmadan); yoğunluk bazlı ders takvimi önerisi; salon sahibine doğal dilde gerçek KPI asistanı; sessiz saat kampanya önerileri; şubeler arası alternatif saat önerisi. Tüm önerileri uygulanabilirlik, mahremiyet ve MVP önceliği açısından puanla.

### 16. Topluluk ve bildirimler

Opt-in salon topluluğu: duyuru, etkinlik, yorum, eğitim içeriği, kulüp hedefleri. Görünürlük, raporlama, moderasyon, engelleme ve minimum yaş politikaları. Bildirim: uygulama içi, push, e-posta, yasal koşullara uygun SMS; rezervasyon, ödeme, ders değişikliği, üyelik ve destek. İşlemsel ile pazarlama bildirimlerini ayır. Kuyruk, tekrar deneme, yinelenen gönderimi önleme, kullanıcı tercihleri.

### 17. Analitik ve raporlama

Üye kazanım/iptal/yenileme; ziyaret ve saatlik yoğunluk; rezervasyon/no-show; ders doluluğu; antrenör seansları; gelir/gider/borç; şube karşılaştırması. Filtreler ve Excel/PDF dışa aktarım. Her metrik için tanım, formül, tarih aralığı, erişim yetkisi ve veri kalitesi belirt. Yapay zekâ rapor yorumunu olgudan ayır.

### 18. Güvenlik ve KVKK

HTTPS, MFA, parola karma algoritması, oturum/cihaz kontrolü, RBAC + nesne ve tenant kontrolleri, audit log, şifreleme, yedek, kurtarma, rate limit, sır yönetimi, güvenli dosya durumu. Tenant A verisi tenant B'ye asla sızmasın; otomatik test yaz. Sağlık, gelişim fotoğrafı ve biyometrik veri risklerini ayrı değerlendir. Veri minimizasyonu, aydınlatma, uygun hukuki sebep, gerektiğinde ayrı rıza, silme/saklama, veri sahibi başvuruları, yurt dışı aktarımlar için hukuk kontrolü. Geliştirme sırasında gerçek üye verisi kullanma.

### 19. Teknoloji ve mimari

Backend Python/Django/Django REST Framework; PostgreSQL, Redis, Celery, Django Channels; frontend Next.js, React, TypeScript, Tailwind; başlangıçta mobil uyumlu PWA, daha sonra React Native/Expo; S3 uyumlu depolama, Docker Compose ve Linux. Modüler monolit yaklaşımı; service/domain sınırları. Modüller: accounts, tenants, branches, memberships, members, billing, payments, booking, attendance, classes, trainers, workouts, progress, employees, assets, crm, support, notifications, analytics, ai, audit, integrations, subscriptions. API sürümleme, pagination/filtering, transaction, idempotency, yetkilendirme ve kapsamlı testler. Üretim için yedekleme, izleme, log, hata takibi, migration ve CI/CD öner.

### 20. UI/UX ilkeleri

Premium ama sade tasarım: koyu lacivert/antrasit, enerjik yeşil, açık ve koyu tema. İşletme panelinde yan menü, üstte şube ve dönem filtreleri, KPI kartı/grafik, aksiyon listesi. Üye mobil alt menü: Ana Sayfa, Rezervasyon, Antrenman, Gelişim, Profil. Rezervasyon temel akışı az adımda tamamlansın. Loading, empty, error, success durumları, açıklayıcı doğrulamalar ve klavye/ekran okuyucu erişilebilirliği. Aynı eğitimi görmemiş personelin bile kolay kullanabileceği dil.

### 21. SaaS iş modeli

Starter: üyelik, QR, temel ödeme/rezervasyon/rapor. Professional: dersler, PT, CRM, gelişim, otomasyon. Business: çok şube, AI/analitik, yoğunluk tahmini, entegrasyon. Enterprise: kurumsal yetki, çok işletme/çok şube, özel entegrasyon. Plan özelliklerini feature flag ile kapat/aç; plan düşürmede kayıt silme. Tenant oluşturma, deneme, abonelik yenileme, gecikme ve kapatma davranışlarına açık iş kuralları tasarla. Fiyatlar pazar doğrulamasına kadar öneri olarak kalsın.

### 22. Kritik uç durumlar

Uyuşmazlıkları ayrı karar tablolarıyla çöz: üyelik bitişi ile ileri rezervasyon; çift kontenjan talebi; ödeme onaylandı ama istemci yanıt alamadı; webhook tekrarı ve çift ödeme; çıkış kaydı atlandı; başka telefonla QR paylaşımı; no-show; eğitmen/şube ani kapanışı; üyelik dondurma ve seans bakiyesi; birden fazla tenant rolü; yetki kaldırma; offline turnike; bekleme listesindeki üyenin hakkı kalmaması; iade sonrası erişim; KVKK veri silme isteği. Her biri için tetik, önkoşul, transaction, hata mesajı, audit olayları ve test üret.

### 23. Geliştirme fazları ve istenen çıktılar

Faz 0 doğrulama ve kullanıcı görüşmeleri. Faz 1 tenant + accounts + RBAC + şube. Faz 2 üyelik ve borç takibi. Faz 3 salon kapasitesi, rezervasyon, QR ve doluluk. Faz 4 üye ekranı, antrenman/gelişim. Faz 5 coach/PT. Faz 6 online ödeme/CRM/operasyon. Faz 7 AI ve tahmin. Faz 8 mobil/ileri entegrasyonlar. Her fazın bağımlılık, backlog, CRUD/API, ERD, UI ekranı, efor/risk, test, kabul kriteri ve 'done' tanımını üret. Önce product brief, persona, user stories, process flows, permission matrix, DB/ERD, API contract, reservation state machine, payment state machine, real-time/event design, security threat model, UI component map, test matrix, MVP scope, pilot plan, backlog sun. Varsayımları etiketle. Kullanıcı istemeden her şeyi tek aşamada kodlama. Tüm çıktılar Türkçe olsun, teknik terimi gerektiğinde İngilizcesiyle ver.

## Uygulama notu

Bu belge, önceki konuşmada oluşturulan GymPilot master promptunun aynı kapsamı koruyan, belgeye uygun yeniden düzenlenmiş sürümüdür. Teknik ve hukuki kararlar canlı işletme koşullarında ayrıca doğrulanmalıdır.

### Kaynak / kontrol notu

KVKK Kurul kararı: 23.12.2022 tarihli 2022/1357, spor salonunda özel nitelikli veriler: https://www.kvkk.gov.tr/Icerik/7594/2022-1357

İlgili Gym yönetim yazılımlarının yaygın temel fonksiyonları: https://www.capterra.com/gym-management-software/
