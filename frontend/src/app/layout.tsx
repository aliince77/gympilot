import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GymPilot | Salonunu Akıllıca Yönet. Gelişimini Özgürce Takip Et.",
  description:
    "Çok kiracılı akıllı spor salonu yönetimi, anlık doluluk, rezervasyon, QR giriş ve AI Coach platformu.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="tr">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-[#060913] text-slate-100 antialiased selection:bg-emerald-500/30 selection:text-emerald-200">
        {children}
      </body>
    </html>
  );
}
