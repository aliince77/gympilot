# GymPilot | Sohbet Arşivi ve Ayrıntılı Master Prompt

> **Kapsam:** Bu sohbet kapsamında paylaşılan proje fikri, 23 başlıklı master prompt, ayrıntılı teknik/iş kuralı blokları, senaryolar, tablolar ve dosya formatı konuşmaları tek Markdown belgesinde toplanmıştır. **Arşiv notu:** Metin, konuşmadaki içeriği koruyarak düzenlenmiş ve kaybolmaması için ayrıntılı eklerle genişletilmiş bir çalışma kopyasıdır; kelimesi kelimesine ham mesaj dökümü değildir.

## Sohbet 1 | Kullanıcının ilk talebi

> Merhaba Gym spor salonları için bir uygulama düşünüyorum, gym yöneticisi yada sahibinin salonun tüm iş ve işlemlerini, üye sporcuların işlemlerini tümüyle yapabileceği üyelerinde uygulama üzerinden kendi gelişimleirin, programlarını ödemelerini rezervasyon işlemlerini (istediği gün ve saat için) uygulamadan salonun yoğunluğunu görüp uygun zaman belirleyip rezervasyon yapabilme, vb bir çok işlemi yapabilecekleri bir senaryo düşün hem salon sahipleri/yöneticileri hem de üyeler için tüm senaryolar için en iyi olanakları sağlayabilen ve fark yaratacak süpriz işlevlerde düşünerek bana çok detaylı bir promp yazabilirmisin?

## Sohbet 1 | Asistanın önerisi

**Proje adı:** GymPilot  
**Slogan:** Salonunu Akıllıca Yönet. Gelişimini Özgürce Takip Et.

**Ürünün dört yüzü:** GymPilot Business, GymPilot Member, GymPilot Coach ve GymPilot Super Admin.

**Temel ürün ilkesi:** Yalnızca sahibi için yönetim aracı değil, üyelerin antrenman öncesi, sırasında ve sonrasında kullanacağı bir dijital fitness ekosistemi. Öncelik üye/üyelik, finans, gerçek doluluk ve rezervasyon altyapısı; ileri sürümlerde AI asistan ve tahmin.

## MASTER PROMPT | Tam kapsamlı yeniden düzenleme

Aşağıdaki bölüm mevcut Word/PDF/Markdown dosyasındaki 23 başlığın bütün içeriğini korur. İzleyen ayrıntılı ekler, ilk sohbet cevabındaki örnekleri, kuralları, ekran listelerini ve tabloları ayrıca toplar.

### 1. Proje vizyonu ve yapay zekânın rolü

```text
Proje: GymPilot. Çok kiracılı (multi-tenant), SaaS tabanlı spor salonu yönetimi ve üye deneyimi platformu tasarla. Senior Software Architect, Product Manager, UX Designer, Security Specialist ve AI Architect gibi birlikte düşün. Kullanıcılar: platform yöneticisi, salon sahibi, salon yöneticisi, resepsiyon, muhasebe, antrenör, grup eğitmeni ve üye. Çözüm, yalnızca üyelik kayıtları değil; üyelik, finans, personel, rezervasyon, yoğunluk, giriş/çıkış, antrenman, gelişim, CRM, ekipman ve raporlamayı bütünleştirsin. Her fonksiyon için amaç, işleyiş, yetki, veri modeli, API, hata koşulları, kullanıcı mesajları ve testleri üret. Varsayımları gerçek gereksinimlerden ayır; ilk sürüm ile ileri sürümleri açıkça ayır.
```


### 2. Ürünler ve roller

```text
GymPilot Business: salon ve şube yönetimi. GymPilot Member: üye self-servis arayüzü. GymPilot Coach: antrenör çalışma alanı. GymPilot Super Admin: platform abonelik ve sistem yönetimi. Roller: Super Admin (SaaS planları, tenant yaşam döngüsü, destek ve kullanım metrikleri), Owner (tüm işletme operasyonu), Manager (günlük operasyon), Reception (kayıt, check-in, tahsilat), Accountant (finans), Trainer (atanan sporcular ve programlar), Group Instructor (dersler), Member (kendi kayıtları). RBAC ve nesne düzeyi erişim kontrolü kullan; kullanıcı birden çok salonda farklı rollere sahip olabilsin. Super Admin'in hassas üye verilerine varsayılan erişimi olmasın.
```


### 3. İşletme dashboard

```text
Aktif üye, bugün gelen, içeride bulunan, rezervasyon, doluluk, iptal, günlük tahsilat, geciken ödeme, yaklaşan üyelik, yeni kayıt, ders doluluğu, personel ve antrenör programı gibi KPI kartları. Kartlardan filtrelenmiş detay kayıtlarına geçiş. Şube ve dönem filtreleri. Yöneticiye gerçeğe dayalı akıllı günlük özet; her göstergede hesaplama tanımı ve son güncellenme zamanı. Eksik veriyi uydurma.
```


### 4. Üyelik yönetimi

```text
Günlük, aylık, dönemlik, yıllık, öğrenci, aile, kurumsal, sınırlı giriş, saat kısıtlı, ders, PT, premium ve çok şubeli paketleri yapılandırılabilir olsun. Paketlerde fiyat, para birimi, süre, giriş limiti, çalışma saatleri, şubeler, ders hakları, rezervasyon limiti, dondurma, iptal ve yenileme kuralları. Kayıt akışı: mükerrer kişi kontrolü, paket seçimi, sözleşme, ödeme planı, hesap aktivasyonu, QR kart. Dondurma, yükseltme, yenileme, transfer ve sonlandırma etkilerini rezervasyon/payments ile tutarlı yönet.
```


### 5. Akıllı rezervasyon

```text
Genel salon, grup dersi, PT, oda/alan ve ileride cihaz rezervasyonu. Üye şube, gün, zaman aralığı, kapasite ve üyelik hakkını görüp işlem yapar. Çakışma, günlük/haftalık limit, minimum/maximum ön süre, iptal penceresi, geç kalma ve no-show kuralları salon bazında yapılandırılabilir. Kontenjan için yarış durumlarında atomik işlem ve veritabanı kilidi/benzersizlik kontrolü kullan; aşırı rezervasyonu önle. Bekleme listesi, yer açılınca süresi sınırlı davet ve öncelik kuralları. İşlem bildirimleri, takvim ekleme, iptal ve şube kapanışında yeniden değerlendirme.
```


### 6. Anlık doluluk ve tahmini yoğunluk

```text
Anlık kişi sayısı giriş/çıkış kayıtlarından, rezervasyon doluluğu zaman dilimi kontenjanından, gelecek yoğunluk ise geçmiş verilerden türetilir: bunları asla aynı metrik olarak gösterme. Sakin, orta, yoğun, çok yoğun açıklamaları; renk yanında metin ve erişilebilir gösterim. Tahmin için geçmiş giriş, rezervasyon, hafta günü, saat, ders planı, tatil ve sezon bilgilerini değerlendir. Veri azsa 'yeterli veri yok' yaz; tahmin hata oranını izle. Üyenin 'kalabalık olmayan akşam saati' tercihi için alternatif saat öner, işlem öncesi kontenjanı tekrar doğrula.
```


### 7. QR giriş ve turnike

```text
Dijital üyelik kartı, kısa ömürlü güvenli QR, kart/NFC ve isteğe bağlı turnike adaptörleri. Check-in sırasında üyelik, şube, saat, rezervasyon, tekrar kullanım ve kapasite kontrolü. Çıkışta mevcut kişi sayısını güncelle; eksik çıkış kayıtlarında kesin doluluk iddiasından kaçın. Manuel resepsiyon girişi, çevrimdışı durum ve sonradan mutabakat senaryoları tasarla. Parmak izi/yüz tanımayı temel koşul yapma.
```


### 8. Üye mobil deneyimi

```text
Home: bugünkü antrenman, yaklaşan rezervasyon, salonun mevcut/tahmini yoğunluğu, haftalık ilerleme, üyelik bitişi, ödeme, eğitmen mesajları ve hızlı rezervasyon. Profil, üyelik geçmişi, ödeme/borç, dondurma talebi, bildirim tercihleri, destek talebi. Spor günlüğü: hareket, set, tekrar, ağırlık, dinlenme, RPE/zorluk, not, tamamlama; egzersiz ve tarih bazlı karşılaştırma. Gelişim: kilo/ölçüm, hedef, kişisel rekor, sıklık, grafik, isteğe bağlı fotoğraf karşılaştırması. Hassas veriler varsayılan özel olsun.
```


### 9. Egzersiz programları

```text
Egzersiz kütüphanesi: ad, açıklama, kas grubu, ekipman, zorluk, örnek video/görsel, alternatifler, güvenlik açıklamaları. Antrenör haftalık/aylık/döngüsel program, hedef ve gün bazlı hareket, set/tekrar/dinlenme tanımlayabilsin. Şablon, program sürüm geçmişi, başlangıç-bitiş tarihleri ve antrenman günlüğü bağlantıları. Ağrı/sakatlık halinde tıbbi iddiada bulunmadan profesyonel destek öner.
```


### 10. Coach ve PT

```text
Antrenör profili, uzmanlık ve müsaitlik, atanan sporcular, gelişim görüntüleme yetkisi, seans takvimi, PT paket ve seans bakiyesi, ücret/komisyon, program atama, mesajlaşma, geri bildirim. Üye antrenör seçer, uygun saat ve oda/kapasiteyi görür, rezervasyon yapar. Çift rezervasyon ve seans hakkı aşımı engellenir. Grup eğitmeni için sınıf listesi ve yoklama.
```


### 11. Finans, ödeme ve muhasebe

```text
Nakit, POS, havale/EFT, güvenli ödeme sağlayıcısı üzerinden online ve tekrarlayan tahsilat. Kart verisini uygulama saklamasın. Üye hesap bakiyesi, vade ve taksit, fiyat farkı, geri ödeme, indirim, kupon, tahsilat mutabakatı ve kasa işlemleri. Ödeme callback/webhook tekrarlarında idempotency kullan. İade ve ters kayıtlar denetlenebilir olsun. Gelir/gider, borç, PT ve paket bazlı finans raporları. Türkiye'de e-Fatura/e-Arşiv için güncel düzenleme ve entegratör doğrulaması iste.
```


### 12. CRM ve iletişim

```text
Potansiyel müşteri aşamaları: yeni, görüşüldü, deneme, teklif, dönüştü, ilgilenmiyor. Segmentler: yeni, ziyaret sıklığı azalan, yenileme yaklaşan, premium, PT kullanan. Onboarding, rezervasyon ve vade hatırlatmaları; ayrı pazarlama izinleri ve tercihler. Destek-talep/şikâyet bileti, durum, sorumlu, çözüm süresi, yorum ve eskalasyon.
```


### 13. Personel, ekipman, tesis

```text
Personel vardiya, izin, görev, yetki, çalışma saatleri ve çakışma kontrolü. Ekipman envanteri: marka/model, seri no, konum, garanti, bakım tarihi, arıza/onarım durumu. Üyeden ekipman arıza bildirimi, bakım iş emri, sorumlu atama, kapanış geri bildirimi. Oda, ders alanı, temizlik, rutin kontroller, özel kapanış ve şubeye özgü zaman çizelgeleri.
```


### 14. AI Coach

```text
Yalnızca yetkilendirilmiş verilerle 'Bugünkü antrenmanım?', 'Geçen aya göre devamlılığım?', 'Yarın en sakin saat?' gibi doğal dil sorularını cevapla. Model çıktıları veri kaynağı/tarih kapsamını gösterebilsin. Rezervasyon/ödeme işlemlerinde ayrı doğrulama ve açık onay gerekir. Tıbbi tanı/tedavi sunma; hassas veriyi sağlayıcıya gereksiz gönderme. Prompt injection, yanlış araç çağrısı ve yetki aşımı testleri yap.
```


### 15. Sürpriz ve farklılaştırıcı özellikler

```text
Akıllı antrenman saati bulucu; alan ve ekipman grubu doluluğu (yalnız güvenilir veriyle); isteğe bağlı spor arkadaşı eşleştirme ve karşılıklı onay; sağlıklı alışkanlık odaklı rozetler; kullanıcının tercihleriyle sadakat/ödül; üye devamlılığı destek fırsatı analizi (ayrımcı profilleme olmadan); yoğunluk bazlı ders takvimi önerisi; salon sahibine doğal dilde gerçek KPI asistanı; sessiz saat kampanya önerileri; şubeler arası alternatif saat önerisi. Tüm önerileri uygulanabilirlik, mahremiyet ve MVP önceliği açısından puanla.
```


### 16. Topluluk ve bildirimler

```text
Opt-in salon topluluğu: duyuru, etkinlik, yorum, eğitim içeriği, kulüp hedefleri. Görünürlük, raporlama, moderasyon, engelleme ve minimum yaş politikaları. Bildirim: uygulama içi, push, e-posta, yasal koşullara uygun SMS; rezervasyon, ödeme, ders değişikliği, üyelik ve destek. İşlemsel ile pazarlama bildirimlerini ayır. Kuyruk, tekrar deneme, yinelenen gönderimi önleme, kullanıcı tercihleri.
```


### 17. Analitik ve raporlama

```text
Üye kazanım/iptal/yenileme; ziyaret ve saatlik yoğunluk; rezervasyon/no-show; ders doluluğu; antrenör seansları; gelir/gider/borç; şube karşılaştırması. Filtreler ve Excel/PDF dışa aktarım. Her metrik için tanım, formül, tarih aralığı, erişim yetkisi ve veri kalitesi belirt. Yapay zekâ rapor yorumunu olgudan ayır.
```


### 18. Güvenlik ve KVKK

```text
HTTPS, MFA, parola karma algoritması, oturum/cihaz kontrolü, RBAC + nesne ve tenant kontrolleri, audit log, şifreleme, yedek, kurtarma, rate limit, sır yönetimi, güvenli dosya durumu. Tenant A verisi tenant B'ye asla sızmasın; otomatik test yaz. Sağlık, gelişim fotoğrafı ve biyometrik veri risklerini ayrı değerlendir. Veri minimizasyonu, aydınlatma, uygun hukuki sebep, gerektiğinde ayrı rıza, silme/saklama, veri sahibi başvuruları, yurt dışı aktarımlar için hukuk kontrolü. Geliştirme sırasında gerçek üye verisi kullanma.
```


### 19. Teknoloji ve mimari

```text
Backend Python/Django/Django REST Framework; PostgreSQL, Redis, Celery, Django Channels; frontend Next.js, React, TypeScript, Tailwind; başlangıçta mobil uyumlu PWA, daha sonra React Native/Expo; S3 uyumlu depolama, Docker Compose ve Linux. Modüler monolit yaklaşımı; service/domain sınırları. Modüller: accounts, tenants, branches, memberships, members, billing, payments, booking, attendance, classes, trainers, workouts, progress, employees, assets, crm, support, notifications, analytics, ai, audit, integrations, subscriptions. API sürümleme, pagination/filtering, transaction, idempotency, yetkilendirme ve kapsamlı testler. Üretim için yedekleme, izleme, log, hata takibi, migration ve CI/CD öner.
```


### 20. UI/UX ilkeleri

```text
Premium ama sade tasarım: koyu lacivert/antrasit, enerjik yeşil, açık ve koyu tema. İşletme panelinde yan menü, üstte şube ve dönem filtreleri, KPI kartı/grafik, aksiyon listesi. Üye mobil alt menü: Ana Sayfa, Rezervasyon, Antrenman, Gelişim, Profil. Rezervasyon temel akışı az adımda tamamlansın. Loading, empty, error, success durumları, açıklayıcı doğrulamalar ve klavye/ekran okuyucu erişilebilirliği. Aynı eğitimi görmemiş personelin bile kolay kullanabileceği dil.
```


### 21. SaaS iş modeli

```text
Starter: üyelik, QR, temel ödeme/rezervasyon/rapor. Professional: dersler, PT, CRM, gelişim, otomasyon. Business: çok şube, AI/analitik, yoğunluk tahmini, entegrasyon. Enterprise: kurumsal yetki, çok işletme/çok şube, özel entegrasyon. Plan özelliklerini feature flag ile kapat/aç; plan düşürmede kayıt silme. Tenant oluşturma, deneme, abonelik yenileme, gecikme ve kapatma davranışlarına açık iş kuralları tasarla. Fiyatlar pazar doğrulamasına kadar öneri olarak kalsın.
```


### 22. Kritik uç durumlar

```text
Uyuşmazlıkları ayrı karar tablolarıyla çöz: üyelik bitişi ile ileri rezervasyon; çift kontenjan talebi; ödeme onaylandı ama istemci yanıt alamadı; webhook tekrarı ve çift ödeme; çıkış kaydı atlandı; başka telefonla QR paylaşımı; no-show; eğitmen/şube ani kapanışı; üyelik dondurma ve seans bakiyesi; birden fazla tenant rolü; yetki kaldırma; offline turnike; bekleme listesindeki üyenin hakkı kalmaması; iade sonrası erişim; KVKK veri silme isteği. Her biri için tetik, önkoşul, transaction, hata mesajı, audit olayları ve test üret.
```


### 23. Geliştirme fazları ve istenen çıktılar

```text
Faz 0 doğrulama ve kullanıcı görüşmeleri. Faz 1 tenant + accounts + RBAC + şube. Faz 2 üyelik ve borç takibi. Faz 3 salon kapasitesi, rezervasyon, QR ve doluluk. Faz 4 üye ekranı, antrenman/gelişim. Faz 5 coach/PT. Faz 6 online ödeme/CRM/operasyon. Faz 7 AI ve tahmin. Faz 8 mobil/ileri entegrasyonlar. Her fazın bağımlılık, backlog, CRUD/API, ERD, UI ekranı, efor/risk, test, kabul kriteri ve 'done' tanımını üret. Önce product brief, persona, user stories, process flows, permission matrix, DB/ERD, API contract, reservation state machine, payment state machine, real-time/event design, security threat model, UI component map, test matrix, MVP scope, pilot plan, backlog sun. Varsayımları etiketle. Kullanıcı istemeden her şeyi tek aşamada kodlama. Tüm çıktılar Türkçe olsun, teknik terimi gerektiğinde İngilizcesiyle ver.
```


---

# Ayrıntılı ekler | İlk kapsamlı yanıttaki işlevler, örnekler ve iş kuralları

## A. Rol ve yetki matrisi

| Rol | Üyeler | Finans | Rezervasyon | Antrenman | Sistem ayarları |
|---|---|---|---|---|---|
| Super Admin | Varsayılan erişim yok | SaaS gelirleri | Platform sağlık metrikleri | Erişim yok | Platform genelinde |
| Salon sahibi | Kendi salonu | Tam yetki | Tam yetki | Yetkiyle | İşletme ve şube |
| Salon yöneticisi | Kendi şubesi/atandığı salon | Yetkiye bağlı | Yönetim | Yetkiye bağlı | Operasyonel |
| Resepsiyon | Kayıt/giriş | Tahsilat yetkisi | Doğrulama ve güncelleme | Yok | Yok |
| Muhasebe | Fatura için gerekli alanlar | Yetkili finans | Gerektikçe | Yok | Yok |
| PT / antrenör | Atanmış sporcular | Kendi seans bilgisi | Kendi takvimi | Program/gelişim | Yok |
| Grup eğitmeni | Ders katılımcıları | Yok | Ders yoklaması | Grup programları | Yok |
| Üye | Kendi bilgileri | Kendi ödeme ve borcu | Kendi rezervasyonları | Kendi program/günlük | Kendi tercihleri |

**İlke:** Menü gizleme tek başına yetkilendirme değildir. Backend, tenant, şube, kişi ve nesne bazında erişimi doğrulamalıdır.

## B. Detaylı rezervasyon ve yoğunluk senaryosu

```text
SMART GYM BOOKING ENGINE

1. Üye salon / şube seçer.
2. Takvimden gün seçer.
3. Salonun açık olduğu zaman dilimleri listelenir.
4. Her dilim için rezervasyona açık yer, tahmini yoğunluk ve varsa güncel giriş/çıkış doluluğu ayrı gösterilir.
5. Üyelik hakları, saat erişimi, aktif rezervasyon limiti ve eşzamanlı çakışma backend tarafından doğrulanır.
6. İşlem veritabanı transaction kapsamında atomik kaydedilir; yarış koşulu kontenjan aşımına yol açamaz.
7. Başarılı rezervasyon kullanıcı takviminde ve yönetici panelinde görünür, bildirim oluşturulur.
8. İptal edilirse kontenjan salınır; bekleme listesi politikasına uygun davet çıkar.
9. Rezervasyon ile check-in uzlaştırılır; no-show için şeffaf ve önceden kabul edilen kurallar uygulanır.

İşletme ayarları:
- Maksimum salon kapasitesi ve ayrılmış kontenjan
- Saat dilimi uzunluğu ve maksimum antrenman süresi
- Rezervasyon açılış/kapanış penceresi
- Günde/haftada kullanıcının maksimum rezervasyonu
- Üye paketine göre haklar / şube yetkisi
- Rezervasyon iptal ve geç kalma toleransı
- Bekleme listesinde öncelik ve teklif süresi
- Grup dersi ve PT kapasitesi
- Salonun kapalı / özel günleri

Görüntüleme düzeyleri:
- Çok sakin (yeşil), sakin (yeşil), orta (sarı), yoğun (turuncu), çok yoğun (kırmızı)
- Renk tek sinyal olmasın, okunabilir etiket ve erişilebilir açıklama verilsin.

Örnek:
Salon kapasitesi: 100
18:00-19:00 aktif rezervasyon: 65
İşletme için ayrılan kontenjan: 10
Yeni rezervasyona açık alan: 25

ANCAK anlık kişi sayısı giriş/çıkış kayıtlarından hesaplanır.
Rezervasyon sayısı ile içeride kişi sayısı birbirinin yerine geçmez.
```

### Örnek doluluk hesaplama

| Gösterge | Örnek | Kaynak |
|---|---:|---|
| Fiziksel kapasite | 100 kişi | İşletme ayarı |
| Aktif rezervasyon | 50 | İlgili zaman aralığı kayıtları |
| Toplam giriş | 30 | Turnike/QR girişleri |
| Toplam çıkış | 10 | Turnike/QR çıkışları |
| Kayıtlara göre içeride | 20 | 30 - 10 |

**Not:** Çıkış kaydı eksikliği varsa gerçek zamanlı doluluk tahmini güven aralığı/durum uyarısıyla sunulmalıdır.

## C. Ürünün ekran mimarisi

### GymPilot Business

- Genel dashboard (KPI, durum, hızlı işlem, AI özet)
- İşletmeler / şubeler / çalışma saatleri / kapasite
- Üye arama, kayıt, profil, sözleşme, üyelik geçmişi
- Paket ve kampanya yöneticisi
- Rezervasyon takvimi, bekleme listesi, no-show
- QR check-in/check-out, turnike hareketleri
- Grup dersleri, eğitmenler, kontenjan
- Ödemeler, borç planı, tahsilatlar, kasa, iadeler
- Personel vardiyaları, görevler ve izinler
- Ekipman envanteri, bakım, arıza biletleri
- CRM/içerik/kampanya ve müşteri talepleri
- Analitik ve rapor merkezi
- Yetki, abonelik, bildirim, entegrasyon ayarları

### GymPilot Member

- Ana sayfa: bugünkü program, tek dokunuşla rezervasyon, yoğunluk, mesajlar, üyelik
- Rezervasyon: şube/gün/saat, ders/PT, bekleme listesi, iptal, geçmiş
- Antrenman: program, tamamlanma, set/tekrar/ağırlık/dinlenme/not
- Gelişim: hedefler, ölçümler, fotoğraf (özel), grafikler, kişisel rekor
- Finans: paket, fatura/ödeme ve yenileme/dondurma talepleri
- AI Coach: gerçek veriyle soru/cevap, öneriler; işlem öncesi onay
- Profil: gizlilik tercihleri, bildirimler, kart, destek

### GymPilot Coach

- Atanan danışanlar ve yetkili gelişim verileri
- Program oluşturucu, hareket şablonları, program versiyonları
- Haftalık çalışma saatleri ve uygunluk
- PT seansları, kullanım bakiyesi ve takvim
- Ders notları, geri bildirim, mesajlaşma
- Tamamlanan seanslar ve performans raporları

### GymPilot Super Admin

- Tenant açılışı, paket tahsisi, abonelik ve ödeme
- Plan/feature flag/limit ve şube sınırı
- Sistem güvenliği/izleme/operasyon denetim kayıtları
- Destek erişim süreçleri; mahremiyet otoritesi kontrolleri

## D. Üyelik kuralları ve örnek akışlar

```text
ÜYE KAYIT AKIŞI
1. Yetkili, iletişim ve temel bilgileri girer.
2. Telefon / e-posta mükerrer kayıt kontrolü yapılır.
3. Şube ve üyelik paketi seçilir.
4. Başlangıç, süresi, erişim saatleri, ders/PT hakları belirlenir.
5. Ödeme planı ve sözleşme uygun erişimle hazırlanır.
6. Hesap aktivasyon bildirimi, dijital üyelik kartı oluşturulur.
7. İlk kullanım ve rezervasyon rehberi gösterilir.

ÜYELİK DONDURMA
- Hak kalan süre ve izin verilen gün sayısı kontrol edilir.
- Gerekli ise yönetici onayı alınır.
- Vade, erişim hakkı ve ileriye dönük rezervasyonlar tutarlı güncellenir.
- Bildirim ve audit event oluşturulur.

ÜYELİK YÜKSELTME
- Eski plan, yeni plan, geçiş tarihi, fiyat farkı açıklanır.
- Kullanılmamış hak ve kalan bakiye politikası hesaplanır.
- İşlem onaylandıktan sonra ödeme/erişim durumu güncellenir.
```

## E. PT, antrenman ve gelişim

```text
PROGRAM ÖRNEĞİ
PAZARTESİ  Göğüs + Triceps
SALI       Sırt + Biceps
ÇARŞAMBA   Dinlenme
PERŞEMBE   Bacak
CUMA       Omuz + Karın

ANTRENMAN GÜNLÜĞÜ ÖRNEĞİ
Bench Press
Set 1: 40 kg x 12
Set 2: 45 kg x 10
Set 3: 50 kg x 8

PT PAKETLERİ
- Tek seans, 5, 10, 20 seans ve aylık paket
- Antrenör müsaitliği, oda/alan, hak ve paket süresi kontrolü
- İptal olursa hak iadesi / ceza politikası açıkça uygulanır
```

Gelişim ölçümleri, sağlıkla ilişkili ve fotoğraf verileri özel erişim sınırlarına tabi olmalı; kullanıcı kendi verisine erişebilmeli, antrenör yalnızca gerekli yetkiyle görebilmelidir.

## F. Finans ve sadakat

```text
TAKSİTLİ ÜYELİK ÖRNEĞİ
12 aylık üyelik: 12.000 TL
Ödeme planı: 4 taksit x 3.000 TL

Her taksit için:
- Tutar
- Vade
- Gerçekleşen ödeme tutarı
- Kalan borç
- Ödeme durumu ve işlem referansı

Olası hatalar:
- İşlem açıkken bağlantı kesildi
- Ödeme gerçekleşti fakat istemci hata gördü
- Aynı webhook iki kez ulaştı
- İade kısmi gerçekleşti
- Yetkili personel tahsilat kaydını düzeltti
```

Ödül fikirleri: üyelik yenileme indirimi, ücretsiz grup dersi, PT tanışma seansı, salon ürün indirimi, arkadaşını getir kampanyası. Hak edilmeyen/tekrarlanan kullanım ve ayrımcı kişiselleştirme engellenmelidir.

## G. İlk yanıttaki 10 sürpriz özellik

| # | Özellik | Fark yaratan senaryo | Aşama |
|---:|---|---|---|
| 1 | GymPilot AI Coach | Üye doğal dilde kendi programını ve geçmişini sorgular | İleri |
| 2 | Smart Workout Time Finder | Tercih ve yoğunlukla alternatif saat önerir | Orta |
| 3 | Equipment Availability | Bölge/ekipman doluluğu gösterir | İleri |
| 4 | Workout Buddy | Opt-in, karşılıklı onayla antrenman arkadaşı | İleri |
| 5 | Gym Achievements | Sağlıklı süreklilik ve kişisel başarı rozetleri | Orta |
| 6 | Membership Retention Intelligence | Ziyaret sıklığı azalınca yönetime destek önerisi | İleri |
| 7 | Smart Class Scheduling | Ders doluluğuna göre yeni saat önerisi | İleri |
| 8 | Gym Rewards | Kurallı sadakat ve avantaj sistemi | Orta |
| 9 | Gym Capacity Optimizer | Daha sakin saatlere yönlendirici alternatifler | İleri |
| 10 | GymPilot Insights | Yönetici doğal dilde gerçek işletme KPI'larını sorar | İleri |

## H. Abonelik paketleri

| Paket | Hedef | Öne çıkan işlevler |
|---|---|---|
| Starter | Küçük salon | Üye, QR, temel rezervasyon, ödeme ve rapor |
| Professional | Orta ölçek | Starter + PT, grup dersleri, CRM, gelişim |
| Business | Büyük işletme | Professional + çok şube, AI, yoğunluk ve entegrasyon |
| Enterprise | Zincir spor salonları | Kurumsal yetki, entegrasyon, özel destek |

Plan değişiminde geçmiş veriler korunur; entitlements ve feature flag'ler sunucu tarafında uygulanır.

## I. MVP öncelik tablosu

| Özellik | Öncelik |
|---|---|
| Salon ve şube yönetimi | Kritik |
| Üye ve üyelik yönetimi | Kritik |
| Ödeme ve borç takibi | Kritik |
| QR giriş ve çıkış | Kritik |
| Akıllı rezervasyon ve yoğunluk | Kritik |
| Üye mobil arayüzü | Kritik |
| Antrenman programları | Yüksek |
| Gelişim takibi | Yüksek |
| Personal Trainer yönetimi | Yüksek |
| AI Coach | Sonraki sürüm |
| Sosyal özellikler | Sonraki sürüm |
| Akıllı ekipman analizi | İleri sürüm |

## J. Önceden sıralanan kritik 25 senaryo

1. Üyeliği sona ermiş kişinin ileri tarihli rezervasyonu.
2. Ödeme devam ederken bağlantı kesintisi.
3. Para çekildi fakat uygulama olumlu yanıt alamadı.
4. Son kontenjana eşzamanlı iki rezervasyon.
5. Üye rezervasyona gelmedi.
6. QR ekran görüntüsünün paylaşılması.
7. Çıkış kaydı olmaması.
8. Antrenör hastalığı nedeniyle ders iptali.
9. Salonun geçici kapanması.
10. PT seansı varken antrenörün çalışma saatinin değişmesi.
11. Dondurma talebiyle çakışan aktif rezervasyonlar.
12. Yönetici yetkisinin geri alınması.
13. Bir üyenin farklı salon üyelikleri.
14. Kullanıcının birden fazla salonda yöneticiliği.
15. Salon SaaS planının düşürülmesi.
16. Çift ödeme.
17. Ödeme iadesi.
18. Salon internet kesintisi.
19. Hesap silme talebi.
20. Salon işletmesinin devri.
21. Ekipman arızası sebebiyle rezervasyona kapama.
22. İki cihazla eşzamanlı rezervasyon.
23. Kapasite doluyken rezervasyonsuz turnike giriş talebi.
24. Bekleme sırası gelince üyeliğin geçersiz olması.
25. Hassas veri işleme izninin geri alınması.

Her senaryo için tetik, yetki/önkoşul, kullanıcıya bilgi, veri güncellemesi, geri alma/uzlaştırma, audit olayı ve test yazılmalıdır.

## K. Teknik modüller ve teslim çıktıları

```text
accounts, tenants, branches, members, memberships, plans,
billing, payments, reservations, attendance, access_control,
trainers, workouts, exercises, progress, classes, staff,
inventory, maintenance, notifications, crm, campaigns,
analytics, ai_assistant, support, audit_logs, subscriptions,
integrations

Teknoloji:
Python + Django + Django REST Framework
Next.js + React + TypeScript + Tailwind CSS
PostgreSQL, Redis, Celery, Django Channels / WebSocket
S3-uyumlu nesne depolama, Docker, Docker Compose, Linux
PWA (ilk sürüm); React Native / Expo (ileride)

Mimari ilkesi:
İlk aşamada modüler monolit; erken mikroservis karmaşıklığından kaçın.

Beklenen çalışma çıktıları:
- Executive Summary / Product Vision / Personas
- Feature Inventory / User Stories / Business Workflows
- Navigation / Information Architecture / UI & UX
- PostgreSQL ERD / Models / REST endpoints
- RBAC + tenant erişim matrisi
- Reservation engine + payment state machine
- Realtime updates + AI integration design
- Security, privacy, observability, tests
- MVP backlog, faz planı, acceptance criteria, pilot launch
- Analiz bitmeden kapsamlı kod üretimine başlama
```

## L. İlk yanıttaki ürün stratejisi ve karşılaştırma tablosu

**Benim önerim:** Üç ayrı bağımsız ürün yerine tek backend ve ortak kullanıcı modeli; rol bazlı Business, Member ve Coach arayüzleri. İlk ticari sürümde akıllı rezervasyon yıldız özellik. Salon sahibine veri temelli dijital işletme asistanı ve üyeye tutarlı yoğunluk bilgisi. İlk pilot müşteri kitlesi: tek şubeli salon, butik fitness stüdyosu, pilates merkezi, PT stüdyosu ve orta ölçekli işletme.

| Fark yaratan özellik | Salon sahibine faydası | Üyeye faydası |
|---|---|---|
| Akıllı yoğunluk ve rezervasyon | Kapasiteyi dengeli yönetir | Daha sakin saatleri seçebilir |
| AI işletme asistanı | Karar desteği sağlar | Operasyonların hızlanması |
| Kişisel antrenman ve gelişim | Eğitmen hizmetini görünür kılar | İlerlemeyi izler |
| Otomatik finans ve CRM | Manuel işleri azaltır | Ödeme/üyelik görünürlüğü |
| Sadakat ve topluluk | Üye etkileşimi için araçlar | Motivasyon ve aidiyet |

Örnek yönetici özeti (temsili): "Bugün 42 rezervasyonunuz var; 6 üyenin ödeme tarihi yaklaşıyor; 3 yenileme talebi bekliyor. Saat 18.00 sonrası için yoğunluk artışı tahmin ediliyor." Bu cümle örnek gösterimdir, gerçek işletme verisi değildir.

---

# Sohbet 2 | Dosya formatı isteği

**Kullanıcı:** "bana bu promtu nasıl verebilirsin pdf, docx, vb."

**Asistanın yanıt özeti:** GymPilot master prompt, Word ve PDF olarak hazırlandı. Belge 23 başlık içerir; önceki uzun promptun birebir ham kopyası değil, belgeye uygun yeniden düzenlenmiş sürümüdür.

- [GymPilot Master Prompt (DOCX)](GymPilot_Master_Prompt.docx)
- [GymPilot Master Prompt (PDF)](GymPilot_Master_Prompt.pdf)

# Sohbet 3 | Markdown formatı talebi

**Kullanıcı:** "İçeriği Markdown olarak ver"

**Asistanın yanıt özeti:** Word içeriğinin UTF-8 Markdown karşılığı oluşturuldu.

- [GymPilot Master Prompt (MD)](GymPilot_Master_Prompt.md)

# Sohbet 4 | Eksiksiz ayrıntı isteği

**Kullanıcı:** "tüm sohbeti özellikle ayrıntılı kod alanlarındaki bilgiler tablolar dahil olacak şekilde bana md olarak verebilir misin ?"

**Çıktı:** Bu dosya; kod bloklarında bulunan teknik/iş kuralı talimatlarını, tablo ve liste örneklerini, 23 bölüm master promptu, ürün stratejisini ve tüm sohbet taleplerinin birleştirilmiş arşivini içerir.

---

## Hukuki ve dış kaynak kontrol notları

- Kişisel Verileri Koruma Kurumu, spor salonunda özel nitelikli verilerin işlenmesiyle ilgili karar özeti: https://www.kvkk.gov.tr/Icerik/7594/2022-1357
- Spor salonu yazılımlarında yaygın özellik listesi: https://www.capterra.com/gym-management-software/

> **Güncellik notu:** Mevzuat, ödeme kuruluşları, mali yükümlülükler ve ürün entegrasyonlarının canlı sistem öncesinde güncel resmî dokümanlarla doğrulanması gerekir.
