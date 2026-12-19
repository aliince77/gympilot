import Link from "next/link";
import { BrandLogo } from "@/components/BrandLogo";

const BENTO_FEATURES = [
  {
    badge: "Atomik Motor",
    title: "Akıllı Rezervasyon & Bekleme Listesi",
    desc: "Son kontenjan için eşzamanlı isteklerde veritabanı kilidi ile aşırı rezervasyonu sıfırlar; iptal anında sıradaki üyeyi otomatik davet eder.",
  },
  {
    badge: "Veri Dürüstlüğü",
    title: "Anlık Doluluk & Yoğunluk Ayrımı",
    desc: "İçerideki gerçek kişi sayısını rezervasyon kontenjanıyla karıştırmaz. Çıkış kaydı yoksa tahmini durumu şeffafça etiketler.",
  },
  {
    badge: "Güvenlik",
    title: "45 Sn Tek Kullanımlık QR Giriş",
    desc: "Ekran görüntüsü paylaşımını engelleyen tek kullanımlık nonce mimarisi. Okutulduğu anda geçersiz olur ve audit log üretir.",
  },
  {
    badge: "Cari Defter",
    title: "Idempotent Finans & Taksit",
    desc: "Değiştirilemez borç/alacak defteri (ledger), çift ödeme korumalı Idempotency-Key ve kısmi/tam iade mutabakatı.",
  },
  {
    badge: "Coach & PT",
    title: "PT Seans Bakiyesi & Grup Dersleri",
    desc: "Eğitmen saat çakışmalarını önler, iptallerde seans hakkını iade eder ve grup dersi yoklamalarını tek ekranda toplar.",
  },
  {
    badge: "AI Coach",
    title: "Kaynak Doğrulamalı Yapay Zekâ",
    desc: "Üyenin yalnız kendi program ve devamlılık verisini yanıtlar; tıbbi tanı vermez, prompt injection denemelerini engeller.",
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
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-300">
            <a href="#ozellikler" className="transition hover:text-white">
              Özellikler
            </a>
            <a href="#ekosistem" className="transition hover:text-white">
              4 Yüzlü Platform
            </a>
            <a href="#mobil-web" className="transition hover:text-white">
              Mobil & Web
            </a>
          </nav>
          <div className="flex items-center gap-3">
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
              Canlı Demo
            </Link>
          </div>
        </div>
      </header>

      {/* Split-Screen Hero */}
      <section className="relative overflow-hidden border-b border-slate-800/60">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-40 left-1/2 h-[420px] w-[760px] -translate-x-1/2 rounded-full bg-emerald-500/10 blur-[120px]"
        />
        <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-12 px-4 py-16 lg:grid-cols-12 lg:py-24">
          <div className="lg:col-span-6">
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Çok Kiracılı Akıllı Spor Salonu Ekosistemi
            </span>
            <h1 className="font-display mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:leading-[1.1]">
              Salonunu Akıllıca Yönet.{" "}
              <span className="bg-gradient-to-r from-emerald-300 to-emerald-500 bg-clip-text text-transparent">
                Gelişimini Özgürce Takip Et.
              </span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300">
              GymPilot; üyelik, cari finans, atomik rezervasyon, anlık salon doluluğu, tek
              kullanımlık QR giriş, PT seansları ve kaynak doğrulamalı AI Coach’u tek modüler
              platformda birleştirir.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Link
                href="/login"
                className="rounded-xl bg-emerald-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
              >
                Demo Hesapla Giriş Yap
              </Link>
              <Link
                href="/member"
                className="rounded-xl border border-slate-700 bg-[#0D1322] px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-slate-500 hover:text-white"
              >
                Üye Deneyimini Gör →
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-6 border-t border-slate-800/80 pt-6 text-xs text-slate-400">
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">45 sn</div>
                <div>Tek Kullanımlık QR</div>
              </div>
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">100%</div>
                <div>Tenant İzolasyonu</div>
              </div>
              <div>
                <div className="font-mono-tabular text-lg font-bold text-white">0</div>
                <div>Aşırı Rezervasyon</div>
              </div>
            </div>
          </div>

          {/* Interactive-looking Product Preview Mockup */}
          <div className="lg:col-span-6">
            <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500/70" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-500/70" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/70" />
                  <span className="ml-2 text-xs font-medium text-slate-400">
                    GymPilot Business — Merkez Şube
                  </span>
                </div>
                <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">
                  Canlı KPI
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
            </div>
          </div>
        </div>
      </section>

      {/* Bento Grid Features */}
      <section id="ozellikler" className="mx-auto max-w-6xl px-4 py-16">
        <div className="max-w-2xl">
          <h2 className="font-display text-2xl font-bold text-white sm:text-3xl">
            Sahadaki Gerçek Sorunlar İçin Tasarlandı
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Turnikesiz salonlardan zincir şubelere kadar veri dürüstlüğünü ve işlem güvenliğini
            merkeze alan modüler mimari.
          </p>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {BENTO_FEATURES.map((item) => (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-800/90 bg-[#0D1322] p-6 transition hover:border-emerald-500/40"
            >
              <span className="inline-block rounded-md bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold text-emerald-300">
                {item.badge}
              </span>
              <h3 className="font-display mt-3 text-lg font-bold text-white">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 4 Faces of GymPilot */}
      <section id="ekosistem" className="border-y border-slate-800/70 bg-[#0D1322]/40">
        <div className="mx-auto max-w-6xl px-4 py-16">
          <h2 className="font-display text-2xl font-bold text-white sm:text-3xl">
            Ürünün Dört Yüzü
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Tek backend, ortak kullanıcı modeli ve rol bazlı özelleştirilmiş arayüzler.
          </p>

          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Link
              href="/business"
              className="group rounded-2xl border border-slate-800 bg-[#0D1322] p-5 transition hover:border-emerald-500"
            >
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                İşletme
              </div>
              <div className="font-display mt-1 text-lg font-bold text-white">
                GymPilot Business
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">
                Şube kapasitesi, KPI özeti, QR check-in, cari tahsilat ve ekipman/CRM yönetimi.
              </p>
              <div className="mt-4 text-xs font-semibold text-emerald-400 group-hover:translate-x-0.5 transition">
                Panele Git →
              </div>
            </Link>

            <Link
              href="/coach"
              className="group rounded-2xl border border-slate-800 bg-[#0D1322] p-5 transition hover:border-emerald-500"
            >
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                Antrenör
              </div>
              <div className="font-display mt-1 text-lg font-bold text-white">
                GymPilot Coach
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">
                Egzersiz kütüphanesi, versiyonlu program atama, grup dersleri ve izinli ölçümler.
              </p>
              <div className="mt-4 text-xs font-semibold text-emerald-400 group-hover:translate-x-0.5 transition">
                Çalışma Alanı →
              </div>
            </Link>

            <Link
              href="/member"
              className="group rounded-2xl border border-slate-800 bg-[#0D1322] p-5 transition hover:border-emerald-500"
            >
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                Üye PWA
              </div>
              <div className="font-display mt-1 text-lg font-bold text-white">
                GymPilot Member
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">
                Yoğunluk bazlı rezervasyon, tek kullanımlık QR kartı, program takibi ve AI Coach.
              </p>
              <div className="mt-4 text-xs font-semibold text-emerald-400 group-hover:translate-x-0.5 transition">
                Üye Ekranı →
              </div>
            </Link>

            <Link
              href="/login"
              className="group rounded-2xl border border-slate-800 bg-[#0D1322] p-5 transition hover:border-emerald-500"
            >
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Platform SaaS
              </div>
              <div className="font-display mt-1 text-lg font-bold text-white">
                Super Admin & Demo
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">
                Starter/Business kota yönetimi, feature flag’ler ve çoklu salon oturum seçimi.
              </p>
              <div className="mt-4 text-xs font-semibold text-slate-300 group-hover:text-emerald-400 transition">
                Giriş Yap →
              </div>
            </Link>
          </div>
        </div>
      </section>

      {/* Mobile & Web Split Showcase */}
      <section id="mobil-web" className="mx-auto max-w-6xl px-4 py-16">
        <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Web & Mobil Uyumlu Tasarım
            </span>
            <h2 className="font-display mt-2 text-2xl font-bold text-white sm:text-3xl">
              Resepsiyonda Masaüstü Hızı, Üyede Mobil Akıcılık
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              İşletme yöneticileri geniş ekranda şube KPI’larını ve saat dilimlerini izlerken,
              üyeler mobil alt menüyle tek dokunuşla sakin saat seçip 45 saniyelik QR kartını
              oluşturur.
            </p>
            <ul className="mt-5 space-y-2 text-sm text-slate-300">
              <li>• Koyu lacivert / antrasit zemin ile düşük göz yorgunluğu</li>
              <li>• JetBrains Mono tabular sayılar ile hizalı KPI ve saatler</li>
              <li>• Mobil alt navigasyon ile tek elle kolay geçiş</li>
            </ul>
          </div>

          {/* Mobile Frame Mockup */}
          <div className="flex justify-center lg:col-span-5">
            <div className="w-72 rounded-[2.2rem] border-4 border-slate-800 bg-[#0D1322] p-4 shadow-2xl">
              <div className="mx-auto mb-3 h-1.5 w-16 rounded-full bg-slate-700" />
              <div className="flex items-center justify-between">
                <BrandLogo size="sm" />
                <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                  Aktif Üye
                </span>
              </div>
              <div className="mt-4 rounded-xl border border-emerald-500/30 bg-[#060913] p-3 text-center">
                <div className="text-[11px] text-slate-400">Tek Kullanımlık Giriş QR</div>
                <div className="font-mono-tabular mt-1.5 text-xs font-bold tracking-wider text-emerald-400">
                  GP-45S-9A8F-2C1B
                </div>
              </div>
              <div className="mt-3 space-y-2">
                <div className="flex items-center justify-between rounded-lg bg-[#141C2F] px-3 py-2 text-xs">
                  <span className="text-white">19:00 – 20:00</span>
                  <span className="text-emerald-400">Çok Sakin</span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-[#141C2F] px-3 py-2 text-xs">
                  <span className="text-white">AI Coach</span>
                  <span className="text-slate-400">Hazır</span>
                </div>
              </div>
              <div className="mt-4 grid grid-cols-4 border-t border-slate-800 pt-2.5 text-center text-[10px] text-slate-400">
                <span className="text-emerald-400 font-semibold">Ana</span>
                <span>Saatler</span>
                <span>Program</span>
                <span>QR</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-[#060913] py-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500">
          <BrandLogo size="sm" />
          <div>GymPilot • Koyu Lacivert / Zümrüt Yeşili Dijital Kurumsal Kimlik</div>
        </div>
      </footer>
    </div>
  );
}
