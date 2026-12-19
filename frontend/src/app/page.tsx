import Link from "next/link";
import { BrandLogo } from "@/components/BrandLogo";

const MODULES = [
  {
    tag: "Operasyon & Kontrol",
    title: "Üyelik, Sözleşme & Çoklu Şube",
    desc: "Günlük, aylık, yıllık, sınırlı giriş veya çok şubeli paketler. Dondurma işlemlerinde çakışan rezervasyonları otomatik iptal edip bitiş tarihini uzatır.",
  },
  {
    tag: "Atomik Motor",
    title: "Akıllı Rezervasyon & Bekleme Listesi",
    desc: "Son kontenjana gelen eşzamanlı isteklerde aşırı rezervasyonu sıfırlar. İptal anında üyeliği geçerli bir sonraki üyeyi sıradan otomatik davet eder.",
  },
  {
    tag: "Erişim Güvenliği",
    title: "45 Sn Tek Kullanımlık QR & Doluluk",
    desc: "Ekran görüntüsü paylaşımını engelleyen tek kullanımlık QR mimarisi. Turnikesiz salonlarda TTL otomatik çıkış ve tahmini doluluk uyarısı sunar.",
  },
  {
    tag: "Cari & Finans",
    title: "Değiştirilemez Defter & Webhook",
    desc: "Nakit, POS, havale ve HMAC-SHA256 imzalı online ödeme webhook’ları. Idempotency-Key ile çift tahsilatı önler, kısmi iadeleri kuruşu kuruşuna işler.",
  },
  {
    tag: "Antrenör & PT",
    title: "PT Seans Bakiyesi & Grup Dersleri",
    desc: "Eğitmen saat çakışmalarını engeller, iptalde seans hakkını iade eder. Versiyonlu antrenman programları ve grup dersi yoklama takibi sağlar.",
  },
  {
    tag: "Fark Yaratan AI",
    title: "Kişisel Diyet, YouTube Tarif & AI Coach",
    desc: "Üyenin programına ve alerjilerine göre Kahvaltı/Öğle/Akşam menü kombinasyonları üretir, popüler YouTube tarifleriyle destekler.",
  },
];

const ROLE_BENEFITS = [
  {
    role: "Salon Sahibi & Yönetici",
    href: "/business",
    cta: "Business Panelini Aç →",
    points: [
      "Tek ekranda anlık içerideki kişi, günlük tahsilat ve yaklaşan yenileme KPI’ları",
      "Şubeler arası kapasite, personel vardiya çakışma kontrolü ve ekipman arıza takibi",
      "Değiştirilemez denetim kayıtları (Audit Log) ve SaaS plan kota yönetimi",
    ],
  },
  {
    role: "Personal Trainer & Eğitmen",
    href: "/coach",
    cta: "Coach Alanını Aç →",
    points: [
      "Egzersiz kütüphanesinden sporcuya özel versiyonlu haftalık program atama",
      "Çift rezervasyonu önleyen PT takvimi ve seans bakiyesi düşümü",
      "KVKK uyumlu gizlilik: yalnızca üyenin paylaşıma açtığı gelişim ölçümlerini görme",
    ],
  },
  {
    role: "Üye & Sporcu (PWA / Mobil)",
    href: "/member",
    cta: "Member Deneyimini Gör →",
    points: [
      "Yoğunluğu görerek (çok sakin – çok yoğun) en uygun saate tek dokunuşla rezervasyon",
      "Kişiye özel kalori/makro planı, 'Ne Yesem?' menü kombinasyonları ve YouTube tarifleri",
      "45 saniyelik güvenli dijital QR giriş kartı ve kaynak doğrulamalı AI Coach",
    ],
  },
];

const SAAS_PLANS = [
  {
    name: "Starter",
    target: "Butik Stüdyo & Tek Salon",
    limit: "1 Şube • Çekirdek",
    features: [
      "Üye kaydı ve üyelik yaşam döngüsü",
      "45 sn tek kullanımlık QR giriş/çıkış",
      "Akıllı rezervasyon & bekleme listesi",
      "Cari defter (Nakit/POS/Havale)",
    ],
    highlight: false,
  },
  {
    name: "Professional",
    target: "Büyüyen Spor Merkezleri",
    limit: "3 Şube • PT & CRM",
    features: [
      "Starter paketindeki tüm özellikler",
      "PT seans paketleri ve grup dersleri",
      "Egzersiz programları ve gelişim takibi",
      "CRM lead yönetimi ve destek biletleri",
    ],
    highlight: true,
  },
  {
    name: "Business",
    target: "Çok Şubeli İşletmeler",
    limit: "10 Şube • AI & Analitik",
    features: [
      "Professional paketindeki tüm özellikler",
      "AI Coach & Kişiye Özel Diyet Motoru",
      "Geçmiş veriden yoğunluk tahmini",
      "Online ödeme webhook & bildirim kuyruğu",
    ],
    highlight: false,
  },
  {
    name: "Enterprise",
    target: "Zincir Kulüpler",
    limit: "Sınırsız • Özel Yetki",
    features: [
      "Çok işletme / çok şube merkezi yönetim",
      "Özel turnike & ERP entegrasyonları",
      "Gelişmiş denetim ve veri izolasyonu",
      "Öncelikli pilot & kurulum desteği",
    ],
    highlight: false,
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      {/* Top Glassmorphic Header */}
      <header className="sticky top-0 z-40 border-b border-slate-800/70 bg-[#060913]/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5">
          <Link href="/">
            <BrandLogo size="md" showTagline />
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-300">
            <a href="#moduller" className="transition hover:text-white">
              Modüller
            </a>
            <a href="#mobil-uygulama" className="transition hover:text-white">
              Mobil Uygulama
            </a>
            <a href="#roller" className="transition hover:text-white">
              Kimler İçin?
            </a>
            <a href="#paketler" className="transition hover:text-white">
              Paketler
            </a>
            <a href="#demo" className="transition hover:text-white">
              Canlı Demo
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/login"
              className="rounded-lg border border-slate-700 bg-[#0D1322] px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-emerald-500/50 hover:text-white"
            >
              Oturum Aç
            </Link>
            <Link
              href="/business"
              className="rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
            >
              Sistemi Dene
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-800/60">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-40 left-1/2 h-[440px] w-[780px] -translate-x-1/2 rounded-full bg-emerald-500/12 blur-[120px]"
        />
        <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-12 px-4 py-16 lg:grid-cols-12 lg:py-22">
          <div className="lg:col-span-6">
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Yeni Nesil Spor Salonu İşletim Sistemi
            </span>
            <h1 className="font-display mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:leading-[1.08]">
              Salonunu Akıllıca Yönet.{" "}
              <span className="bg-gradient-to-r from-emerald-300 to-emerald-500 bg-clip-text text-transparent">
                Üye Sadakatini Zirveye Taşı.
              </span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300">
              Üyelik, cari tahsilat, atomik rezervasyon, anlık salon doluluğu, 45 saniyelik QR
              giriş, PT yönetimi ve yapay zekâ destekli diyet/antrenman deneyimini tek platformda
              toplayın. Gelir kaçağını durdurun, üyelerinizi salona bağlayın.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <a
                href="#demo"
                className="rounded-xl bg-emerald-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
              >
                Canlı Demo ile Hemen Test Et
              </a>
              <Link
                href="/member"
                className="rounded-xl border border-slate-700 bg-[#0D1322] px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500 hover:text-white"
              >
                Üye & Diyet Deneyimi →
              </Link>
            </div>
            <div className="mt-8 grid grid-cols-3 gap-4 border-t border-slate-800/80 pt-6 text-xs text-slate-400">
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">0 Aşım</div>
                <div>Atomik Kontenjan</div>
              </div>
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">45 sn</div>
                <div>Replay Korumalı QR</div>
              </div>
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">AI + Diyet</div>
                <div>Kişiye Özel Menüler</div>
              </div>
            </div>
          </div>

          {/* Live Command Center Preview */}
          <div className="lg:col-span-6">
            <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500/70" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-500/70" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/70" />
                  <span className="ml-2 text-xs font-medium text-slate-400">
                    GymPilot Yönetim Merkezi — Canlı Önizleme
                  </span>
                </div>
                <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">
                  Gerçek Zamanlı
                </span>
              </div>

              <div className="mt-4 grid grid-cols-3 gap-3">
                <div className="rounded-xl border border-slate-800 bg-[#141C2F] p-3">
                  <div className="text-[11px] text-slate-400">İçerideki Kişi</div>
                  <div className="font-mono-tabular mt-1 text-xl font-bold text-emerald-400">
                    38 / 100
                  </div>
                  <div className="mt-1 text-[10px] text-slate-400">Durum: Orta</div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-[#141C2F] p-3">
                  <div className="text-[11px] text-slate-400">Aktif Üyelik</div>
                  <div className="font-mono-tabular mt-1 text-xl font-bold text-white">412</div>
                  <div className="mt-1 text-[10px] text-amber-300">6 yenileme yakın</div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-[#141C2F] p-3">
                  <div className="text-[11px] text-slate-400">Günlük Tahsilat</div>
                  <div className="font-mono-tabular mt-1 text-xl font-bold text-white">
                    18.500 ₺
                  </div>
                  <div className="mt-1 text-[10px] text-emerald-400">Idempotent</div>
                </div>
              </div>

              <div className="mt-4 rounded-xl border border-slate-800 bg-[#060913] p-4">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-white">18:00 – 19:00 Akşam Slotu</span>
                  <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                    Yoğun • 14 yer kaldı
                  </span>
                </div>
                <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                  <div className="h-full w-[76%] rounded-full bg-gradient-to-r from-emerald-500 to-amber-400" />
                </div>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                  <div className="text-[11px] text-emerald-300 font-semibold">
                    Üye Diyet & Menü Motoru
                  </div>
                  <div className="mt-1 text-slate-300">
                    Akşam: Fırın hindi göğsü, brokoli & kinoa (~522 kcal)
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                  <div className="text-[11px] text-emerald-300 font-semibold">
                    Ekipman & Bakım
                  </div>
                  <div className="mt-1 text-slate-300">
                    Koşu Bandı #1: Aktif • 0 açık arıza bileti
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Why GymPilot / Modüller */}
      <section id="moduller" className="mx-auto max-w-6xl px-4 py-16">
        <div className="max-w-2xl">
          <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
            Uçtan Uca Modüler Mimari
          </span>
          <h2 className="font-display mt-2 text-2xl font-bold text-white sm:text-3xl">
            Tek Sistem, Sıfır Veri Dağınıklığı
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Excel tablolarını, kopuk WhatsApp gruplarını ve kâğıt formları geride bırakın.
            İşletmenizin tüm süreçleri tek veritabanında konuşur.
          </p>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {MODULES.map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-800/90 bg-[#0D1322] p-6 transition hover:border-emerald-500/40"
            >
              <span className="inline-block rounded-md bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold text-emerald-300">
                {item.tag}
              </span>
              <h3 className="font-display mt-3 text-lg font-bold text-white">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Mobile App Showcase */}
      <section id="mobil-uygulama" className="border-t border-slate-800/70 bg-[#0D1322]/30">
        <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-12 px-4 py-16 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              GymPilot Mobil & PWA Deneyimi
            </span>
            <h2 className="font-display mt-2 text-2xl font-bold text-white sm:text-3xl">
              Üyenizin Cebindeki Dijital Spor & Beslenme Asistanı
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              Üyeleriniz iOS/Android (Expo) veya mobil tarayıcı (PWA) üzerinden resepsiyona
              ihtiyaç duymadan tüm işlemlerini tek ekrandan yönetir:
            </p>
            <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                <div className="font-semibold text-emerald-300">1. 45 Sn Tek Kullanımlık QR</div>
                <p className="mt-1 text-slate-400">
                  Turnike ve resepsiyonda ekran görüntüsü paylaşımını engelleyen dinamik geçiş.
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                <div className="font-semibold text-emerald-300">2. Uygulama İçi Online Ödeme</div>
                <p className="mt-1 text-slate-400">
                  Üyelik taksitlerini, kalan borcu ve e-cüzdan bakiyesini doğrudan mobilden öder.
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                <div className="font-semibold text-emerald-300">3. Kişisel Diyet & YouTube Tarif</div>
                <p className="mt-1 text-slate-400">
                  Antrenman gününe göre Kahvaltı/Öğle/Akşam menü kombinasyonları ve tarifler.
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                <div className="font-semibold text-emerald-300">4. Tarih/Saatli Gelişim Fotoğrafı</div>
                <p className="mt-1 text-slate-400">
                  Fiziksel değişim fotoğraflarını KVKK gizliliğiyle tarih ve saat damgalı saklar.
                </p>
              </div>
            </div>
          </div>

          <div className="flex justify-center lg:col-span-5">
            <div className="w-80 rounded-[2.5rem] border-4 border-slate-800 bg-[#0D1322] p-5 shadow-2xl">
              <div className="mx-auto mb-3 h-1.5 w-16 rounded-full bg-slate-700" />
              <div className="flex items-center justify-between">
                <BrandLogo size="sm" />
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-300">
                  Aktif Üye
                </span>
              </div>

              <div className="mt-4 rounded-xl border border-emerald-500/30 bg-[#060913] p-3 text-center">
                <div className="text-[10px] text-slate-400">Turnike Giriş Kodu (45 sn)</div>
                <div className="font-mono-tabular mt-1 text-xs font-bold tracking-wider text-emerald-400">
                  GP-45S-8F2A-9C1D
                </div>
              </div>

              <div className="mt-3 space-y-2 text-xs">
                <div className="flex items-center justify-between rounded-lg bg-[#141C2F] px-3 py-2">
                  <span className="text-white">18:00 – 19:00</span>
                  <span className="text-emerald-400">Sakin • Rezervasyon ✓</span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-[#141C2F] px-3 py-2">
                  <span className="text-white">Akşam Ne Yesem?</span>
                  <span className="text-rose-300">▶ YouTube Tarif</span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-[#141C2F] px-3 py-2">
                  <span className="text-white">Kalan Borç: 450,00 ₺</span>
                  <span className="rounded bg-emerald-500 px-2 py-0.5 text-[10px] font-bold text-slate-950">
                    Online Öde
                  </span>
                </div>
              </div>

              <div className="mt-4 grid grid-cols-4 border-t border-slate-800 pt-2.5 text-center text-[10px] text-slate-400">
                <span className="font-semibold text-emerald-400">Ana</span>
                <span>Saatler</span>
                <span>Diyet</span>
                <span>Ödeme</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Role-Based Value Prop */}
      <section id="roller" className="border-y border-slate-800/70 bg-[#0D1322]/40">
        <div className="mx-auto max-w-6xl px-4 py-16">
          <h2 className="font-display text-2xl font-bold text-white sm:text-3xl">
            Her Rol İçin Özel Tasarlanmış Deneyim
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            İşletmeci finansı, antrenör programları, üye ise gelişimini ve beslenmesini takip eder.
          </p>

          <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-3">
            {ROLE_BENEFITS.map((rb) => (
              <div
                key={rb.role}
                className="flex flex-col justify-between rounded-2xl border border-slate-800 bg-[#0D1322] p-6"
              >
                <div>
                  <h3 className="font-display text-lg font-bold text-white">{rb.role}</h3>
                  <ul className="mt-4 space-y-2.5 text-sm text-slate-300">
                    {rb.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2">
                        <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <Link
                  href={rb.href}
                  className="mt-6 inline-block text-xs font-bold text-emerald-400 hover:text-emerald-300"
                >
                  {rb.cta}
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* SaaS Packages */}
      <section id="paketler" className="mx-auto max-w-6xl px-4 py-16">
        <div className="max-w-2xl">
          <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
            Ölçeklenebilir SaaS Paketleri
          </span>
          <h2 className="font-display mt-2 text-2xl font-bold text-white sm:text-3xl">
            Salonunuzun Büyüklüğüne Uygun Plan
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Plan değişikliklerinde geçmiş verileriniz asla silinmez; özellikler sunucu tarafında
            anında açılıp kapatılır.
          </p>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {SAAS_PLANS.map((plan) => (
            <div
              key={plan.name}
              className={`rounded-2xl border p-6 ${
                plan.highlight
                  ? "border-emerald-500/60 bg-[#0D1322] shadow-lg shadow-emerald-500/10"
                  : "border-slate-800 bg-[#0D1322]"
              }`}
            >
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg font-bold text-white">{plan.name}</h3>
                {plan.highlight && (
                  <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                    Popüler
                  </span>
                )}
              </div>
              <div className="mt-1 text-xs text-slate-400">{plan.target}</div>
              <div className="font-mono-tabular mt-3 text-xs font-semibold text-emerald-400">
                {plan.limit}
              </div>
              <ul className="mt-4 space-y-2 text-xs text-slate-300">
                {plan.features.map((f) => (
                  <li key={f}>• {f}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* Instant Live Demo Credentials CTA */}
      <section id="demo" className="border-t border-slate-800/70 bg-[#0D1322]/60">
        <div className="mx-auto max-w-4xl px-4 py-16 text-center">
          <span className="inline-block rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300">
            Kurulumsuz Anında İnceleyin
          </span>
          <h2 className="font-display mt-3 text-2xl font-bold text-white sm:text-3xl">
            GymPilot’ı Şimdi Canlı Hesaplarla Test Edin
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Aşağıdaki demo hesaplarla giriş yaparak işletme KPI’larını, üye kaydı/tahsilatı,
            program atamayı, QR üretimi ve kişiye özel diyet motorunu deneyimleyebilirsiniz.
          </p>

          <div className="mt-8 grid grid-cols-1 gap-4 text-left sm:grid-cols-2">
            <div className="rounded-2xl border border-slate-800 bg-[#060913] p-5">
              <div className="text-xs font-semibold uppercase text-emerald-400">
                İşletme & Antrenör Demo
              </div>
              <div className="font-mono-tabular mt-2 text-sm text-white">
                Kullanıcı: <span className="text-emerald-300">owner_demo</span> • Parola:{" "}
                <span className="text-emerald-300">demo1234</span>
              </div>
              <Link
                href="/login"
                className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
              >
                Business / Coach Girişi →
              </Link>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-[#060913] p-5">
              <div className="text-xs font-semibold uppercase text-emerald-400">
                Üye & Diyet Motoru Demo
              </div>
              <div className="font-mono-tabular mt-2 text-sm text-white">
                Kullanıcı: <span className="text-emerald-300">member_demo</span> • Parola:{" "}
                <span className="text-emerald-300">demo1234</span>
              </div>
              <Link
                href="/login"
                className="mt-4 inline-block rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-500/20"
              >
                Member Girişi →
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-[#060913] py-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500">
          <BrandLogo size="sm" />
          <div>GymPilot • Çok Kiracılı Akıllı Spor Salonu Yönetimi & Üye Deneyimi Platformu</div>
        </div>
      </footer>
    </div>
  );
}
