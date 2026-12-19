# GymPilot | Dijital Kurumsal Kimlik Rehberi

> **Marka Vaadi:** *Salonunu Akıllıca Yönet. Gelişimini Özgürce Takip Et.*  
> **Tasarım Dili:** "The Modern Operator" — Koyu lacivert/antrasit zemin üzerinde katmanlı yüzey derinliği (surface stepping), enerjik zümrüt yeşili vurgu ve yüksek okunaklılık.

---

## 1. Logo ve Amblem (`BrandLogo`)

* **Konsept:** Altıgen dinamik kalkan içinde yükselen **nabız/pilot kanadı** çizgisi; hem fiziksel gücü/disiplini hem de akıllı otopilot yönetimini temsil eder.
* **Kullanım:** Koyu zeminde `#10B981` → `#34D399` gradyan amblem + `#F8FAFC` / `#10B981` çift tonlu wordmark (`Gym` + `Pilot`).
* **Bileşen:** `frontend/src/components/BrandLogo.tsx`

---

## 2. Renk Paleti (Design Tokens)

| Token | Hex | Kullanım Alanı |
|---|---|---|
| `--gp-bg` | `#060913` | Ana sayfa ve uygulama arka planı (Obsidian Navy) |
| `--gp-surface-1` | `#0D1322` | Kartlar, yan paneller, navigasyon |
| `--gp-surface-2` | `#141C2F` | İkincil kartlar, hover, tablo başlıkları |
| `--gp-border` | `#1E293B` | İnce yüzey sınırları ("quiet chrome") |
| `--gp-accent` | `#10B981` | Birincil CTA butonları, aktif durumlar, başarı |
| `--gp-accent-glow` | `#34D399` | Vurgu metinleri, grafik/nabız çizgileri |
| `--gp-text-primary` | `#F8FAFC` | Başlıklar ve ana metin |
| `--gp-text-muted` | `#94A3B8` | İkincil açıklamalar ve etiketler |

### Anlamsal Yoğunluk & Durum Renkleri
* **Çok Sakin / Sakin / Aktif:** `#10B981` (Zümrüt Yeşili)
* **Orta / Tahmini Veri Uyarısı:** `#F59E0B` (Kehribar)
* **Yoğun:** `#F97316` (Turuncu)
* **Çok Yoğun / Arıza / Hata:** `#EF4444` (Kırmızı)

---

## 3. Tipografi Sistemi

| Rol | Yazı Tipi | Ağırlık & Özellik |
|---|---|---|
| **Başlıklar (Display / H1–H3)** | `Plus Jakarta Sans` | 700–800, sıkı tracking (`-0.02em`) |
| **Gövde ve Arayüz (Body / UI)** | `Inter` | 400–600, yüksek ekran okunaklılığı |
| **Sayısal KPI, Saat ve QR Kodları** | `JetBrains Mono` | `tabular-nums` ile hizalı veri gösterimi |

---

## 4. Web ve Mobil Arayüz İlkeleri

* **Web (Business & Coach):** Geniş Bento Grid KPI kartları, şube/tarih filtre barı, temiz veri tabloları ve net durum rozetleri.
* **Mobil (Member PWA):** Tek elle kullanıma uygun alt navigasyon çubuğu (`Ana Sayfa`, `Rezervasyon`, `Program`, `QR & Profil`), büyük dokunma hedefleri ve tek dokunuşla QR kartı.
