# GymPilot | Faz 1–3 API Kontratları ve Otomatik Test Matrisi

> **Bağlantılı Doküman:** [01-cekirdek-mvp-tasarimi.md](file:///d:/Projeler/gympilot/docs/01-cekirdek-mvp-tasarimi.md)
> **Kapsam:** Faz 1 (Auth/Tenant/RBAC/Şube), Faz 2 (Üye/Üyelik/Cari/Tahsilat) ve Faz 3 (Zaman Dilimi/Rezervasyon/Bekleme Listesi/QR Giriş-Çıkış/Doluluk).

---

## 1. API Tasarım Standartları

* **Taban URL:** `/api/v1/`
* **Kimlik Doğrulama:** `Authorization: Bearer <access_token>` (JWT).
* **Tenant Bağlamı:** İşletme/üye endpoint'lerinde `X-Tenant-ID: <uuid>` başlığı zorunludur. Backend, kullanıcının bu tenant üzerinde aktif `TenantMembership` kaydı olduğunu doğrular.
* **Idempotency:** Finansal yazma işlemlerinde (`POST /payments`, `POST /payments/{id}/refund`) `Idempotency-Key: <uuid>` başlığı zorunludur.
* **Standart Hata Zarfı:**
```json
{
  "code": "BOOKING_SLOT_FULL",
  "message": "Seçtiğiniz saat az önce doldu. Bekleme listesine katılabilirsiniz.",
  "details": {
    "time_slot_id": "uuid",
    "available_spots": 0
  }
}
```

---

## 2. Faz 1–3 REST API Kontratları

### A. Kimlik, Tenant ve Şube (`accounts`, `tenants`, `rbac`)

| Endpoint | Metot | Yetkili Roller | Amaç ve Kritik Kurallar |
|---|---|---|---|
| `/api/v1/auth/login` | `POST` | Herkes | E-posta/telefon + parola ile JWT döner. |
| `/api/v1/auth/me` | `GET` | Oturumlu | Kullanıcı profili ve üye/yönetici olduğu `tenants` + `roles` listesini döner. |
| `/api/v1/branches` | `GET` | Tenant içi tüm roller | Aktif şubeleri ve çalışma/kapasite ayarlarını listeler. |
| `/api/v1/branches` | `POST` | `Owner` | Yeni şube oluşturur (SaaS planındaki şube limiti kontrol edilir). |
| `/api/v1/branches/{branch_id}` | `PATCH` | `Owner`, `Manager` (kendi şubesi) | Kapasite, auto-checkout TTL, iptal penceresi ve no-show ayarlarını günceller. |

---

### B. Üye, Paket ve Üyelik (`members`, `memberships`)

| Endpoint | Metot | Yetkili Roller | Amaç ve Kritik Kurallar |
|---|---|---|---|
| `/api/v1/members` | `POST` | `Owner`, `Manager`, `Reception` | Yeni üye kaydı. Telefon/e-posta tenant içinde mükerrerse `409 DUPLICATE_MEMBER` döner. |
| `/api/v1/plans` | `GET` | Tenant içi tüm roller | Aktif üyelik paketlerini listeler (`price`, `duration_days`, `entry_limit`, `branch_scope`). |
| `/api/v1/memberships` | `POST` | `Owner`, `Manager`, `Reception` | Üyelik başlatır ve aynı transaction içinde `LedgerEntry (DEBIT)` + taksit planını oluşturur. |
| `/api/v1/memberships/{id}/freeze` | `POST` | `Owner`, `Manager`, `Member` (kendi) | `[start_date, end_date]` aralığında dondurur. Çakışan `confirmed`/`waitlisted` rezervasyonları iptal edip kontenjanı salar. |
| `/api/v1/memberships/{id}/upgrade` | `POST` | `Owner`, `Manager`, `Reception` | Eski paketi `transferred` yapar, fiyat farkını `LedgerEntry` olarak işler, yeni paketi açar. |

#### Örnek İstek/Yanıt: `POST /api/v1/memberships/{id}/freeze`
```json
// Request
{
  "start_date": "2026-12-20",
  "end_date": "2026-12-30",
  "reason": "Seyahat"
}

// Response (200 OK)
{
  "membership_id": "uuid",
  "status": "frozen",
  "new_end_date": "2027-02-10",
  "cancelled_bookings_count": 2,
  "cancelled_booking_ids": ["uuid-1", "uuid-2"]
}
```

---

### C. Cari Hesap ve Tahsilat (`billing`)

| Endpoint | Metot | Yetkili Roller | Amaç ve Kritik Kurallar |
|---|---|---|---|
| `/api/v1/members/{member_id}/ledger` | `GET` | `Owner`, `Accountant`, `Reception`, `Member` (kendi) | Üyenin tüm borç/alacak hareketlerini ve hesaplanan güncel `net_balance` değerini döner. |
| `/api/v1/payments` | `POST` | `Owner`, `Accountant`, `Reception` | `Idempotency-Key` zorunlu. Nakit/POS/Havale tahsilatı işler, `LedgerEntry (CREDIT_PAYMENT)` ekler. |
| `/api/v1/payments/{id}/refund` | `POST` | `Owner`, `Accountant` | `Idempotency-Key` zorunlu. Kısmi veya tam iade yapar, ters `LedgerEntry` yazar. |

---

### D. Zaman Dilimi, Rezervasyon ve Bekleme Listesi (`booking`)

| Endpoint | Metot | Yetkili Roller | Amaç ve Kritik Kurallar |
|---|---|---|---|
| `/api/v1/branches/{branch_id}/slots` | `GET` | Tenant içi tüm roller | `?date=YYYY-MM-DD`. Her slot için `available_spots` (rezervasyon) ve `occupancy` (anlık/tahmini) **ayrı** döner. |
| `/api/v1/bookings` | `POST` | `Member` (kendi), `Reception`, `Manager`, `Owner` | `TimeSlot` satırını `SELECT FOR UPDATE` ile kilitler; üyelik tarih/hak/çakışma kontrolü yapar. |
| `/api/v1/bookings/{id}/cancel` | `POST` | `Member` (kendi), `Reception`, `Manager`, `Owner` | İptal penceresi uygunsa `cancelled` yapar, kontenjanı salar ve bekleme listesini tetikler. |
| `/api/v1/waitlist` | `POST` | `Member` (kendi), `Reception` | Dolu slota sıraya girer. |
| `/api/v1/waitlist/{id}/accept` | `POST` | `Member` (kendi) | Süreli `invited` durumundaki daveti `confirmed` rezervasyona çevirir. |

#### Örnek Yanıt: `GET /api/v1/branches/{branch_id}/slots?date=2026-12-20`
```json
{
  "branch_id": "uuid",
  "date": "2026-12-20",
  "slots": [
    {
      "time_slot_id": "uuid",
      "start_time": "18:00",
      "end_time": "19:00",
      "max_capacity": 100,
      "reserved_count": 65,
      "walkin_reserved": 10,
      "available_spots": 25,
      "density_label": "yoğun",
      "user_booking_status": null
    }
  ]
}
```

---

### E. QR Giriş/Çıkış ve Anlık Doluluk (`attendance`)

| Endpoint | Metot | Yetkili Roller | Amaç ve Kritik Kurallar |
|---|---|---|---|
| `/api/v1/attendance/qr-token` | `POST` | `Member` (kendi) | Redis'te 45 sn TTL'li tek kullanımlık `nonce` oluşturup imzalı QR payload döner. |
| `/api/v1/attendance/check-in` | `POST` | `Reception`, `Manager`, `Owner`, Turnike adaptörü | QR `nonce` veya manuel `member_id` alır; üyelik, şube, aktif rezervasyon ve kapasiteyi doğrular, `nonce`'u tüketir. |
| `/api/v1/attendance/check-out` | `POST` | `Reception`, `Manager`, `Owner`, Turnike adaptörü | Açık `CheckInEvent` kaydını kapatır; çıkış zamanını yazar. |
| `/api/v1/branches/{branch_id}/occupancy` | `GET` | Tenant içi tüm roller | Anlık içerideki tahmini/gerçek kişi sayısını ve veri kalitesi bayrağını (`is_estimated`, `auto_checkout_count`) döner. |

---

## 3. Otomatik Test Matrisi (Faz 1–3)

Geliştirme sırasında her fazın `Done` kabul edilebilmesi için aşağıdaki test kategorilerinin otomatik (pytest) olarak yazılması ve geçmesi zorunludur:

| Test ID | Kategori | Senaryo | Beklenen Sonuç |
|---|---|---|---|
| `SEC-01` | **Tenant İzolasyonu** | Tenant A kullanıcısı, `X-Tenant-ID: Tenant_B` veya Tenant B'ye ait `member_id` ile istek atar. | `403 Forbidden` veya `404 Not Found`; veri asla sızmaz. |
| `SEC-02` | **Super Admin Sınırı** | `Super Admin` token'ı ile `/api/v1/members` veya `/api/v1/members/{id}/ledger` çağrılır. | `403 Forbidden`. |
| `SEC-03` | **Nesne Düzeyi Yetki** | `Member A`, `Member B`'nin rezervasyonunu iptal etmeye veya borcunu görmeye çalışır. | `403 Forbidden`. |
| `CON-01` | **Yarış Durumu (Race Condition)** | `available_spots = 1` olan slota 2 farklı üye aynı anda `POST /bookings` gönderir (multi-thread test). | Tam olarak 1 istek `201 Created`, diğeri `409 Conflict`; `reserved_count` asla kapasiteyi aşmaz. |
| `FIN-01` | **Ödeme Idempotency** | Aynı `Idempotency-Key` ile `POST /payments` art arda 2 kez çağrılır. | Tek `PaymentTransaction` ve tek `LedgerEntry` oluşur; ikinci çağrı ilk başarılı yanıtı döner. |
| `FIN-02` | **Kısmi İade & Cari Bakiye** | 12.000 TL üyelik + 3.000 TL tahsilat + 1.000 TL iade sonrası `ledger` sorgulanır. | `net_balance` tam olarak `10.000 TL` borç olarak hesaplanır. |
| `BIZ-01` | **Üyelik Bitiş Sınırı** | Üyeliği 25 Aralık'ta biten üye, 26 Aralık için `POST /bookings` dener. | `422 Unprocessable Entity` (`MEMBERSHIP_EXPIRED_FOR_DATE`). |
| `BIZ-02` | **Dondurma & Rezervasyon** | Üyenin 22 Aralık'ta `confirmed` rezervasyonu varken 20–25 Aralık dondurulur. | Üyelik `frozen` olur, 22 Aralık rezervasyonu `cancelled` olur, `available_spots` +1 artar. |
| `BIZ-03` | **Bekleme Listesi Geçerlilik** | Bekleme listesindeki 1. sıradaki üyenin üyeliği `expired` iken yer açılır. | 1. üye `skipped` yapılır, davet 2. sıradaki geçerli üyeye gider. |
| `ATT-01` | **QR Replay Koruması** | Aynı `qr_token` ile 2 kez `check-in` denenir. | İlk istek `200 OK`, ikinci istek `403 QR_TOKEN_ALREADY_USED`. |
| `ATT-02` | **Auto-Checkout TTL** | Çıkış basmayan üyenin `expected_checkout_at` süresi geçtikten sonra periyodik görev çalışır. | Kayıt `auto_checked_out` olur; `/occupancy` yanıtında `is_estimated: true` döner. |
