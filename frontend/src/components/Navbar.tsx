"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearStoredAuth, getPortalForRole, getStoredAuth } from "@/lib/api";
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
  const [storedRole, setStoredRole] = useState<string | null>(null);

  useEffect(() => {
    setStoredRole(getStoredAuth().role);
  }, [role]);

  const effectiveRole = role || storedRole;
  const portalHref = getPortalForRole(effectiveRole);
  const portalLabel =
    portalHref === "/business"
      ? "Gym Yönetimi"
      : portalHref === "/coach"
      ? "Antrenör Alanı"
      : "Sporcu Paneli";

  const handleLogout = () => {
    clearStoredAuth();
    setStoredRole(null);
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
            <Link href={effectiveRole ? portalHref : "/"} className="focus:outline-none">
              <BrandLogo size="md" />
            </Link>
            {effectiveRole && (
              <nav className="hidden md:flex items-center gap-1.5">
                <Link href={portalHref} className={linkClass(portalHref)}>
                  {portalLabel}
                </Link>
                <Link href="/profile" className={linkClass("/profile")}>
                  Profilim
                </Link>
              </nav>
            )}
          </div>

          <div className="flex items-center gap-2.5 text-xs">
            {tenantName && (
              <span className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-[#0D1322] px-2.5 py-1.5 text-slate-200">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                {tenantName} {effectiveRole ? `(${effectiveRole})` : ""}
              </span>
            )}
            <Link
              href="/login"
              className="rounded-lg border border-slate-700/80 bg-[#0D1322] px-3 py-1.5 font-medium text-slate-200 transition hover:border-emerald-500/50 hover:text-white"
            >
              {effectiveRole ? "Hesap Değiştir" : "Oturum Aç"}
            </Link>
            {effectiveRole && (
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

      {/* Mobile Bottom Navigation Bar — strictly scoped to active role */}
      {effectiveRole && (
        <nav className="fixed bottom-0 left-0 right-0 z-40 grid grid-cols-2 border-t border-slate-800/90 bg-[#060913]/95 backdrop-blur-md md:hidden">
          <Link href={portalHref} className={mobileLinkClass(portalHref)}>
            <span>{portalLabel}</span>
          </Link>
          <Link href="/profile" className={mobileLinkClass("/profile")}>
            <span>Profilim</span>
          </Link>
        </nav>
      )}
    </>
  );
}
