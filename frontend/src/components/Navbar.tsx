"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearStoredAuth } from "@/lib/api";
import { BrandLogo } from "@/components/BrandLogo";

export function Navbar({
  tenantName,
  role,
  onLogout,
}: {
  tenantName?: string;
  role?: string;
  onLogout?: () => void;
}) {
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    clearStoredAuth();
    if (onLogout) onLogout();
    router.push("/login");
  };

  const linkClass = (href: string) =>
    `px-3 py-1.5 rounded-lg text-sm font-medium transition ${
      pathname === href
        ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
        : "text-slate-300 hover:text-white hover:bg-slate-800/70"
    }`;

  const mobileLinkClass = (href: string) =>
    `flex flex-col items-center justify-center py-2 text-[11px] font-medium transition ${
      pathname === href ? "text-emerald-400" : "text-slate-400 hover:text-slate-200"
    }`;

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#060913]/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-6">
            <Link href="/" className="focus:outline-none">
              <BrandLogo size="md" />
            </Link>
            <nav className="hidden md:flex items-center gap-1.5">
              <Link href="/business" className={linkClass("/business")}>
                Business
              </Link>
              <Link href="/coach" className={linkClass("/coach")}>
                Coach
              </Link>
              <Link href="/member" className={linkClass("/member")}>
                Member
              </Link>
            </nav>
          </div>

          <div className="flex items-center gap-2.5 text-xs">
            {tenantName && (
              <span className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-[#0D1322] px-2.5 py-1.5 text-slate-200">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                {tenantName} {role ? `(${role})` : ""}
              </span>
            )}
            <Link
              href="/login"
              className="rounded-lg border border-slate-700/80 bg-[#0D1322] px-3 py-1.5 font-medium text-slate-200 transition hover:border-emerald-500/50 hover:text-white"
            >
              Oturum / Salon
            </Link>
            {tenantName && (
              <button
                onClick={handleLogout}
                className="rounded-lg bg-slate-800/80 px-3 py-1.5 font-medium text-slate-300 transition hover:bg-rose-500/20 hover:text-rose-300"
              >
                Çıkış
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Mobile Bottom Navigation Bar */}
      <nav className="fixed bottom-0 left-0 right-0 z-40 grid grid-cols-4 border-t border-slate-800/90 bg-[#060913]/95 backdrop-blur-md md:hidden">
        <Link href="/" className={mobileLinkClass("/")}>
          <span>Ana Sayfa</span>
        </Link>
        <Link href="/business" className={mobileLinkClass("/business")}>
          <span>Business</span>
        </Link>
        <Link href="/coach" className={mobileLinkClass("/coach")}>
          <span>Coach</span>
        </Link>
        <Link href="/member" className={mobileLinkClass("/member")}>
          <span>Member</span>
        </Link>
      </nav>
    </>
  );
}
