"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  apiFetch,
  ApiError,
  AuthMeResponse,
  getPortalForRole,
  setStoredAuth,
  TenantRole,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

type PortalType = "business" | "coach" | "member";

const PORTALS: { id: PortalType; label: string; hint: string; demo: string }[] = [
  { id: "business", label: "Gym Yönetimi", hint: "Sahip / Yönetici / Resepsiyon", demo: "owner_demo" },
  { id: "coach", label: "Antrenör", hint: "PT / Grup Eğitmeni", demo: "coach_demo" },
  { id: "member", label: "Sporcu / Üye", hint: "Üye Girişi & Diyet & QR", demo: "member_demo" },
];

export default function LoginPage() {
  const router = useRouter();
  const [portal, setPortal] = useState<PortalType>("business");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [tenants, setTenants] = useState<TenantRole[]>([]);
  const [token, setToken] = useState<string | null>(null);

  const roleMatchesPortal = (role: string, target: PortalType) => {
    if (target === "member") return role === "member";
    if (target === "coach") return role === "trainer" || role === "group_instructor";
    return ["owner", "manager", "reception", "accountant"].includes(role);
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<{ access: string }>("/auth/login/", {
        method: "POST",
        tenantId: null,
        body: JSON.stringify({ username, password }),
      });
      setStoredAuth(res.access);
      setToken(res.access);

      const me = await apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null });
      const matching = me.tenants.filter((t) => roleMatchesPortal(t.role, portal));
      const candidates = matching.length > 0 ? matching : me.tenants;

      if (candidates.length === 0) {
        setError("Bu kullanıcı için tanımlı bir salon rolü bulunamadı.");
        return;
      }

      if (matching.length === 0) {
        setError(
          `Bu hesap '${PORTALS.find((p) => p.id === portal)?.label}' girişi için yetkili değil. Lütfen doğru giriş tipini seçin.`
        );
        return;
      }

      if (candidates.length === 1) {
        const t = candidates[0];
        setStoredAuth(res.access, t.tenant_id, t.role);
        router.push(getPortalForRole(t.role));
      } else {
        setTenants(candidates);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Giriş yapılamadı.");
    } finally {
      setLoading(false);
    }
  };

  const selectTenant = (t: TenantRole) => {
    if (!token) return;
    setStoredAuth(token, t.tenant_id, t.role);
    router.push(getPortalForRole(t.role));
  };

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      <Navbar />
      <main className="mx-auto flex max-w-lg flex-col justify-center px-4 py-12">
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6 shadow-2xl">
          <h1 className="font-display text-xl font-bold text-white">GymPilot Giriş Portalı</h1>
          <p className="mt-1 text-xs text-slate-400">
            Devam etmek için giriş tipinizi seçin; içeride yalnızca kendi rolünüze ait ekranlar
            görünür.
          </p>

          {/* 3-Portal Role Selector */}
          <div className="mt-5 grid grid-cols-3 gap-2">
            {PORTALS.map((p) => {
              const active = portal === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => {
                    setPortal(p.id);
                    setError(null);
                  }}
                  className={`rounded-xl border p-3 text-left transition ${
                    active
                      ? "border-emerald-500/60 bg-emerald-500/15 text-white"
                      : "border-slate-800 bg-[#060913] text-slate-400 hover:border-slate-700 hover:text-slate-200"
                  }`}
                >
                  <div className="text-xs font-bold">{p.label}</div>
                  <div className="mt-0.5 text-[10px] opacity-80">{p.hint}</div>
                  <div className="font-mono-tabular mt-1.5 text-[10px] text-emerald-400">
                    {p.demo}
                  </div>
                </button>
              );
            })}
          </div>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
              {error}
            </div>
          )}

          {tenants.length === 0 ? (
            <form onSubmit={handleLogin} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Kullanıcı Adı
                </label>
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                  placeholder={PORTALS.find((p) => p.id === portal)?.demo}
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Parola</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                  placeholder="••••••••"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-emerald-500 px-4 py-2.5 text-sm font-bold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
              >
                {loading
                  ? "Giriş yapılıyor..."
                  : `${PORTALS.find((p) => p.id === portal)?.label} Girişi Yap`}
              </button>
            </form>
          ) : (
            <div className="mt-6 space-y-3">
              <p className="text-sm font-medium text-slate-200">
                Devam etmek istediğiniz salonu seçin:
              </p>
              {tenants.map((t) => (
                <button
                  key={`${t.tenant_id}-${t.role}`}
                  onClick={() => selectTenant(t)}
                  className="flex w-full items-center justify-between rounded-xl border border-slate-700 bg-[#060913] p-3 text-left transition hover:border-emerald-500"
                >
                  <div>
                    <div className="font-semibold text-white">{t.tenant_name}</div>
                    <div className="text-xs text-slate-400">Rol: {t.role}</div>
                  </div>
                  <span className="text-xs font-medium text-emerald-400">Seç →</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
