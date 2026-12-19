"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  apiFetch,
  ApiError,
  AuthMeResponse,
  setStoredAuth,
  TenantRole,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [tenants, setTenants] = useState<TenantRole[]>([]);
  const [token, setToken] = useState<string | null>(null);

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
      if (me.tenants.length === 1) {
        const t = me.tenants[0];
        setStoredAuth(res.access, t.tenant_id);
        if (t.role === "member") router.push("/member");
        else if (t.role === "trainer" || t.role === "group_instructor") router.push("/coach");
        else router.push("/business");
      } else {
        setTenants(me.tenants);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Giriş yapılamadı.");
    } finally {
      setLoading(false);
    }
  };

  const selectTenant = (t: TenantRole) => {
    if (!token) return;
    setStoredAuth(token, t.tenant_id);
    if (t.role === "member") router.push("/member");
    else if (t.role === "trainer" || t.role === "group_instructor") router.push("/coach");
    else router.push("/business");
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar />
      <main className="mx-auto flex max-w-md flex-col justify-center px-4 py-16">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-xl">
          <h1 className="text-xl font-bold text-white">GymPilot Oturum Aç</h1>
          <p className="mt-1 text-sm text-slate-400">
            Salon yönetimi veya üye işlemleri için giriş yapın.
          </p>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">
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
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                  placeholder="kullanici_adi"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Parola
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                  placeholder="••••••••"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
              >
                {loading ? "Giriş yapılıyor..." : "Giriş Yap"}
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
                  className="flex w-full items-center justify-between rounded-xl border border-slate-700 bg-slate-950 p-3 text-left transition hover:border-emerald-500"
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
