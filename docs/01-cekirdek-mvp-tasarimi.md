# GymPilot | Faz 1–3 Çekirdek MVP Mimari ve Tasarım Dokümanı

> **Amaç:** Bu doküman, `GymPilot` master promptunda tanımlanan analiz-öncelikli yaklaşım doğrultusunda **Faz 1 (Tenant, Accounts, RBAC, Şube)**, **Faz 2 (Üyelik ve Cari/Borç Takibi)** ve **Faz 3 (Kapasite, Akıllı Rezervasyon, QR Giriş/Çıkış ve Doluluk)** için tekilleştirilmiş, uygulamaya hazır çekirdek tasarımı sunar.
>
> **İlke:** Master prompt Bölüm 23 gereği bu aşamada kapsamlı kod üretilmez; önce sınırlar, veri modeli, durum makineleri (state machines) ve kritik uç durum kuralları kesinleştirilir.

---

## 1. Varsayımlar ve MVP Kapsam Sınırı

Aşağıdaki maddeler master prompttaki açık gereksinimlerden ayrı olarak **`[Varsayım]`** etiketiyle işaretlenmiştir:

* `[Varsayım 1 - Turnike Gerçeği]` Pilot müşterilerin (tek şubeli salonlar, butik stüdyolar) önemli bir kısmında fiziksel çıkış turnikesi olmayacaktır. Bu nedenle sistem, eksik çıkış kayıtlarına karşı **şube bazlı tahmini kalış süresi (TTL / auto-checkout)** ve **resepsiyon manuel çıkışı** ile çalışacak; ancak bu yolla üretilen içerideki kişi sayısını UI'da *"tahmini"* uyarısıyla gösterecektir.
* `[Varsayım 2 - Faz 2 Ödeme Kapsamı]` Faz 2'de online sanal POS (iyzico/PayTR) ve e-Fatura/e-Arşiv entegrasyonu yerine **nakit, fiziksel POS ve havale/EFT tahsilat kayıtları + taksit/cari defter (ledger)** modeli kurulacaktır. Online ödeme webhook'ları ve idempotency altyapısı veri modelinde şimdiden yer alacak, entegrasyon Faz 6'da açılacaktır.
* `[Varsayım 3 - Tek Veritabanı, Paylaşımlı Şema]` Çok kiracılı (multi-tenant) yapıda başlangıç için ayrı DB yerine **paylaşımlı PostgreSQL şeması + zorunlu `tenant_id` izolasyonu** (backend servis katmanı + testlerle doğrulanmış) kullanılacaktır.
* `[Varsayım 4 - Başlangıç İstemcisi]` Üye ve işletme arayüzleri ilk aşamada **Next.js (mobil uyumlu PWA)** üzerinden sunulacak, React Native/Expo Faz 8'e bırakılacaktır.

### Faz 1–3 Kapsam Özeti

| Kapsam | Dahil Edilenler (Faz 1–3) | Ertelenenler (Faz 4+) |
|---|---|---|
| **Çekirdek & Yetki** | Tenant, Şube (`Branch`), Kullanıcı, Çoklu Rol (`RBAC`), Audit Log | Kurumsal çoklu işletme devir otomasyonu (Faz 6+) |
| **Üyelik & Finans** | Paket tanımları, Üye kaydı, Dondurma/Yükseltme/İptal, Taksit planı, Cari defter (Ledger), Nakit/POS/Havale kaydı | Online sanal POS, e-Fatura/e-Arşiv (Faz 6) |
| **Rezervasyon & Giriş** | Zaman dilimi (`TimeSlot`) kapasitesi, Atomik rezervasyon, Bekleme listesi, No-show kuralı, Kısa ömürlü QR, Manuel check-in/out, Anlık/Tahmini doluluk | PT seans/oda rezervasyonu (Faz 5), AI yoğunluk tahmini (Faz 7), Ekipman doluluğu (Faz 8) |

---

## 2. Kanonik Modül Haritası (Modüler Monolit)

Master promptun Bölüm 19 ve Bölüm K'deki modül listeleri tekilleştirilerek Django modüler monolit yapısı (`backend/apps/`) için aşağıdaki kanonik yapıya indirilmiştir:

```text
backend/apps/
├── core/            # Ortak base modeller, TenantScopedMixin, pagination, hata tipleri
├── accounts/        # Kimlik doğrulama (Auth, MFA, oturum), User profili
├── tenants/         # Tenant (işletme), SaaS abonelik planı, feature flags, şubeler (Branch)
├── rbac/            # Rol tanımları, Tenant/Branch bazlı yetki atamaları (Bölüm 2 & A)
├── members/         # Üye profili, mükerrer kontrolü, sözleşme/KVKK onayları
├── memberships/     # Üyelik paketleri (Plan), aktif üyelikler, dondurma/yükseltme kayıtları
├── billing/         # Cari hesap defteri (Ledger), taksit planı, indirim/kupon, ödeme kayıtları
├── booking/         # Kapasite ayarları, zaman dilimleri (TimeSlot), rezervasyon & bekleme listesi
├── attendance/      # QR token üretimi/doğrulama, giriş/çıkış olayları, anlık doluluk hesabı
├── audit/           # Değiştirilemez (append-only) denetim kayıtları
│
│   # --- Faz 4 ve Sonrasında Aktive Edilecek Modüller ---
├── workouts/        # (Faz 4-5) Egzersiz kütüphanesi, programlar, antrenman günlüğü, gelişim
├── trainers/        # (Faz 5) PT profilleri, müsaitlik, seans bakiyesi, grup dersleri
├── operations/      # (Faz 6) Personel vardiya, ekipman envanteri, bakım/arıza biletleri
├── crm/             # (Faz 6) Lead takibi, segmentler, destek biletleri, bildirim motoru
└── analytics_ai/    # (Faz 7) Raporlama, yoğunluk tahmini, AI Coach & Insights
```

---

## 3. RBAC ve Çoklu Rol (Multi-Tenant) Yetki Tasarımı

Bir kullanıcı aynı anda **Salon A'da `Owner`**, **Salon B'de `Member`** olabilir. Bu nedenle rol bilgisi `User` tablosunda değil, `TenantMembership` ara tablosunda tutulur.

### Yetki Katmanları
1. **Tenant İzolasyonu:** Her API isteği (Super Admin platform endpoint'leri hariç) aktif `X-Tenant-ID` veya URL/token bağlamında çözülür; sorgular varsayılan olarak `tenant_id` ile filtrelenir.
2. **Şube (Branch) Kapsamı:** `Manager`, `Reception`, `Trainer` rolleri belirli bir `branch_id` listesine kısıtlanabilir; `Owner` tüm şubelere erişir.
3. **Nesne Düzeyi Kontrol (Object-Level Access):** `Member` yalnızca kendi `member_id` kayıtlarını (kendi rezervasyonu, kendi borcu, kendi QR'ı) okuyabilir/güncelleyebilir.
4. **Super Admin Sınırı:** `Super Admin` yalnızca `tenants`, `subscriptions` ve sistem sağlık metriklerine erişir; üye kimlik/finans/gelişim verilerine varsayılan erişimi kapalıdır (destek talebi halinde yalnızca denetimli/loglu geçici erişim politikası uygulanır).

---

## 4. PostgreSQL Veri Modeli (ERD - Faz 1–3)

```mermaid
erDiagram
    User ||--o{ TenantMembership : "has_roles"
    Tenant ||--o{ TenantMembership : "contains"
    Tenant ||--o{ Branch : "owns"
    Tenant ||--o{ MembershipPlan : "defines"
    Tenant ||--o{ Member : "registers"

    Branch ||--o{ TimeSlot : "schedules"
    Branch ||--o{ CheckInEvent : "records"

    Member ||--o{ Membership : "subscribes"
    MembershipPlan ||--o{ Membership : "template_for"
    Membership ||--o{ MembershipFreeze : "freezes"

    Member ||--o{ LedgerEntry : "has_ledger"
    Membership ||--o{ LedgerEntry : "generates"
    Member ||--o{ PaymentTransaction : "pays"

    Member ||--o{ Booking : "books"
    TimeSlot ||--o{ Booking : "allocates"
    TimeSlot ||--o{ WaitlistEntry : "queues"
    Member ||--o{ WaitlistEntry : "waits"

    Member ||--o{ CheckInEvent : "enters_exits"
    Booking ||--o| CheckInEvent : "reconciles"
```

### Kritik Tablo ve Kısıt (Constraint) Kararları

1. **`Booking` (Aşırı Rezervasyonu Önleme):**
   * `TimeSlot` satırı rezervasyon sırasında `SELECT ... FOR UPDATE` ile kilitlenir.
   * `TimeSlot.reserved_count + TimeSlot.reserved_for_walkin <= TimeSlot.max_capacity` kontrolü veritabanı `CHECK` constraint'i ile garanti altına alınır.
   * Aynı üyenin aynı zaman dilimine çift kayıt atmasını önlemek için `(time_slot_id, member_id)` üzerinde kısmi benzersiz indeks (`WHERE status IN ('confirmed', 'invited', 'checked_in')`) tanımlanır.
2. **`LedgerEntry` + `PaymentTransaction` (Finansal Tutarlılık):**
   * Üye borcu tek bir `balance` sütununda elle güncellenmez; her üyelik satışı (`DEBIT`), indirim/iade (`CREDIT_ADJUSTMENT`) ve tahsilat (`CREDIT_PAYMENT`) **değiştirilemez defter kaydı (`LedgerEntry`)** olarak eklenir.
   * `PaymentTransaction` tablosunda `idempotency_key` (UUID, unique per tenant) zorunludur; çift istek veya tekrarlanan webhook aynı işlemi ikinci kez işlemez.
3. **`CheckInEvent` (QR ve Doluluk Güvenliği):**
   * QR kod statik `member_id` içermez; kısa ömürlü (örn. 30–60 sn TTL) imzalı/tek kullanımlık bir `qr_token` (Redis'te doğrulanan `jti` / nonce) taşır. Ekran görüntüsü paylaşımını engellemek için kullanıldığı anda geçersiz kılınır.
   * Çıkış kaydı olmayan girişler için `expected_checkout_at` alanı tutulur; şubenin belirlediği süre (örn. 120 dk) dolduğunda sistem kaydı `auto_checked_out` olarak işaretler.

---

## 5. Kritik State Machine'ler (Durum Makineleri)

### A. Üyelik Yaşam Döngüsü (`Membership`)

```mermaid
stateDiagram-v2
    [*] --> pending_activation : "Kayıt oluşturuldu"
    pending_activation --> active : "İlk ödeme/aktivasyon tamam"
    active --> frozen : "Dondurma onaylandı"
    frozen --> active : "Dondurma süresi bitti / erken açıldı"
    active --> expired : "Bitiş tarihi geçti veya giriş hakkı doldu"
    active --> cancelled : "İptal / iade işlemi"
    frozen --> cancelled : "İptal işlemi"
    active --> transferred : "Başka pakete yükseltme / devir"
```

* **Kural:** `frozen`, `expired` veya `cancelled` durumuna geçen üyeliğin gelecekteki `confirmed` rezervasyonları aynı transaction içinde otomatik iptal edilir ve kontenjan bekleme listesine salınır.

### B. Akıllı Rezervasyon Motoru (`Booking`)

```mermaid
stateDiagram-v2
    [*] --> confirmed : "Kontenjan uygun + hak geçerli"
    [*] --> waitlisted : "Kontenjan dolu"
    waitlisted --> invited : "Yer açıldı (Süreli davet)"
    invited --> confirmed : "Üye süresi içinde onayladı"
    invited --> expired : "Davet süresi doldu (sıradaki davet edilir)"
    confirmed --> checked_in : "QR/Resepsiyon girişi"
    confirmed --> cancelled : "İptal penceresi içinde iptal"
    confirmed --> no_show : "Slot + geç kalma toleransı geçti"
    checked_in --> completed : "Çıkış yapıldı veya auto-checkout"
```

### C. Ödeme ve Taksit (`PaymentTransaction`)

```mermaid
stateDiagram-v2
    [*] --> initiated : "Tahsilat başlatıldı (idempotency_key)"
    initiated --> succeeded : "Nakit/POS onayı veya Gateway callback"
    initiated --> failed : "Red / zaman aşımı"
    succeeded --> partially_refunded : "Kısmi iade (Ledger ters kayıt)"
    succeeded --> refunded : "Tam iade (Ledger ters kayıt)"
```

---

## 6. Faz 1–3 Kritik Uç Durum (Edge Case) Karar Tablosu

Master prompt Bölüm J'deki senaryolardan Faz 1–3'ü doğrudan ilgilendiren en kritik 7 tanesi için kesin sistem davranışı:

| # | Senaryo | Tetik / Önkoşul | Sistem Kararı ve Transaction Davranışı | Audit & Kullanıcı Mesajı |
|---|---|---|---|---|
| **1** | **Son kontenjana eşzamanlı 2 rezervasyon** | `available_spots == 1`, iki paralel `POST /bookings` isteği | `TimeSlot` satırı `SELECT FOR UPDATE` ile kilitlenir. İlk işlem `confirmed` olur (`reserved_count + 1`). İkinci işlem `available_spots == 0` görür, transaction başarısız olur (`409 Conflict`). | Audit: `booking.conflict_rejected`. Kullanıcıya: *"Seçtiğiniz saat az önce doldu. Bekleme listesine katılabilirsiniz."* |
| **2** | **Üyeliği sona ermiş / bitecek kişinin ileri rezervasyonu** | Seçilen `slot_date > membership.end_date` | Rezervasyon doğrulama motoru slot tarihini `membership.end_date` ile karşılaştırır; tarih üyelik dışındaysa reddeder (`422 Unprocessable Entity`). | Audit: `booking.denied_membership_window`. Kullanıcıya: *"Üyeliğiniz bu tarihten önce sona eriyor. Yenileme yaparak rezervasyon alabilirsiniz."* |
| **3** | **Dondurma talebiyle çakışan aktif rezervasyonlar** | Üye veya yönetici `[D1, D2]` aralığı için dondurma onaylar | Aynı transaction içinde `[D1, D2]` aralığındaki `confirmed` / `waitlisted` rezervasyonlar `cancelled` yapılır, kontenjan salınır ve bekleme listesi tetiklenir. | Audit: `membership.frozen_bookings_cancelled`. Kullanıcıya iptal edilen rezervasyonların listesi bildirilir. |
| **4** | **Çıkış kaydı olmaması (Turnikesiz salon)** | Üye giriş yaptı ama çıkış basmadı | `expected_checkout_at` (ör. giriş + 120 dk) geçince arka plan işi kaydı `auto_checked_out` yapar. Dashboard'da metrik *"Tahmini içerideki kişi"* olarak etiketlenir. | Audit: `attendance.auto_checkout`. UI'da eksik çıkış uyarısı gösterilir; kesin sayı iddiası yapılmaz. |
| **5** | **QR ekran görüntüsü paylaşımı** | Başka cihazdan eski/kopya QR okutulur | QR içindeki `nonce` 45 saniye ömürlüdür ve ilk doğrulamada Redis'ten silinir (tek kullanımlık). İkinci okutmada `403 Forbidden` döner. | Audit: `access.qr_replay_attempt`. Resepsiyon ekranına *"Geçersiz veya süresi dolmuş QR"* uyarısı düşer. |
| **6** | **Bekleme sırası gelince üyeliğin geçersiz olması** | Kontenjan açılır, sıradaki üyenin üyeliği artık `expired`/`frozen` | Bekleme listesi işçisi davet göndermeden önce üyelik durumunu ve kalan hakkını doğrular; geçersizse bu kaydı `skipped` yapıp bir sonraki üyeye geçer. | Audit: `waitlist.skipped_invalid_membership`. |
| **7** | **Ödeme gerçekleşti ama istemci yanıt alamadı / Çift ödeme** | İstemci timeout alır ve aynı `idempotency_key` ile tekrar dener | Backend `idempotency_key` üzerinden mevcut `succeeded` kaydı döner, ikinci kez tahsilat/ledger kaydı açmaz. | Audit: `payment.idempotent_replay`. Kullanıcıya mevcut başarılı ödeme özeti gösterilir. |

---

## 7. Sonraki Adım Önerisi

Bu çekirdek tasarım onaylandığında iki yoldan biriyle devam edebiliriz:
1. **API Kontratları ve Test Matrisi:** Faz 1–3 için REST endpoint listesi, istek/yanıt şemaları ve yukarıdaki 7 uç durum için otomatik test senaryolarının çıkarılması.
2. **Proje İskeletinin Kurulması:** `d:\Projeler\gympilot` altında Django + DRF + PostgreSQL + Redis (Docker Compose) ve Next.js modüler monolit iskeletinin oluşturulması.
