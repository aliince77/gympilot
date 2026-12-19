# GymPilot vs GymPro | Derinlemesine Karşılaştırma ve Tamamlama Yol Haritası

> **Amaç:** Türkiye'nin köklü spor salonu yazılımlarından **GymPro (Argedan)** ile **GymPilot** platformunun özellik, mimari ve kullanıcı deneyimi açısından karşılaştırılması; eksiklerin adım adım kapatılması.

---

## 1. GymPilot'ın Önde Olduğu / Fark Yarattığı Alanlar

| Alan | GymPilot Avantajı |
|---|---|
| **Kişiye Özel Diyet & Menü Motoru** | Mifflin-St Jeor kalori/makro hesabı, alerjen ikamesi, antrenman programına göre *"Kahvaltı / Öğle / Akşam Ne Yesem?"* dinamik kombinasyon üretimi ve popüler YouTube tarif bağlantıları. |
| **Kaynak Doğrulamalı AI Coach** | Üyenin kendi program, devamlılık ve beslenme verilerini yanıtlayan; prompt injection ve tıbbi tanı korumalı yapay zekâ asistanı. |
| **Veri Dürüstlüğü & Yoğunluk Tahmini** | Anlık içerideki kişi sayısı ile rezervasyon kontenjanını kesin olarak ayırır; eksik çıkışta `auto-checkout` uyarısı verir, yetersiz veride *"yeterli veri yok"* der. |
| **Modern Cloud-Native SaaS** | Multi-tenant izolasyon, `Starter/Pro/Business/Enterprise` feature flag'leri, `Idempotency-Key` ödemeler, `SELECT FOR UPDATE` atomik rezervasyon, Next.js PWA + Expo mobil. |

---

## 2. GymPro'da Olup GymPilot'ta Eksik Olan Modüller (Adım Adım Yol Haritası)

| Öncelik | Eksik Modül / Özellik | Açıklama | Planlanan Adım |
|---|---|---|---|
| **1 (Yüksek)** | **Pasif Üye / Kayıp Önleme Radarı (Retention)** | Aktif üyeliği olup son 14+ gündür salona hiç giriş yapmayan üyeleri otomatik tespit edip yöneticinin paneline düşürmek ve *"Sizi Özledik"* bildirimi tetiklemek. | **Adım A** (`analytics_ai` + `/business`) |
| **2 (Yüksek)** | **Mini POS / Ürün Satışı & Üye E-Cüzdanı** | Su, protein içeceği, havlu vb. yan ürün kataloğu, stok düşümü ve üye bakiyesinden/cüzdanından hızlı satış. | **Adım B** (`billing` / `operations`) |
| **3 (Orta)** | **Turnike Donanım Adaptörü & Dolap Zimmeti** | Mevcut 45 sn tek kullanımlık QR doğrulamasının fiziksel turnike rölesine (HTTP/MQTT webhook) bağlanması ve günlük/aylık dolap atama takibi. | **Adım C** (`attendance` / `operations`) |
| **4 (Orta)** | **Ölçüm & Program Yenileme Hatırlatıcıları** | Program bitiş tarihi yaklaşan veya 30 gündür ölçüm almayan üyeler için eğitmene/üyeye otomatik Celery hatırlatması. | **Adım D** (`workouts` + `notifications`) |
