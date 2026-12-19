"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  ApiError,
  AuthMeResponse,
  getStoredAuth,
  ProfileData,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

export default function ProfilePage() {
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [specialties, setSpecialties] = useState("");
  const [bio, setBio] = useState("");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const loadProfile = useCallback(async () => {
    const { token, tenantId: activeTenantId } = getStoredAuth();
    if (!token || !activeTenantId) return;
    try {
      const [meData, pData] = await Promise.all([
        apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null }),
        apiFetch<ProfileData>("/auth/profile/"),
      ]);
      setMe(meData);
      setProfile(pData);
      setFirstName(pData.first_name || "");
      setLastName(pData.last_name || "");
      setEmail(pData.email || "");
      setPhone(pData.phone || "");
      setSpecialties(pData.specialties || "");
      setBio(pData.bio || "");
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Profil yüklenemedi.",
      });
    }
  }, []);

  useEffect(() => {
    const { tenantId: storedTenant } = getStoredAuth();
    setTenantId(storedTenant);
    setMounted(true);
    loadProfile();
  }, [loadProfile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      const updated = await apiFetch<ProfileData>("/auth/profile/", {
        method: "PUT",
        body: JSON.stringify({
          first_name: firstName,
          last_name: lastName,
          email,
          phone,
          specialties,
          bio,
        }),
      });
      setProfile(updated);
      setFeedback({ type: "ok", msg: "Profil bilgileriniz güncellendi." });
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Profil kaydedilemedi.",
      });
    }
  };

  const { role: storedRole } = getStoredAuth();
  const activeTenant = me?.tenants.find((t) => t.tenant_id === tenantId);

  return (
    <div className="min-h-screen bg-[#060913] pb-16 text-slate-100 md:pb-0">
      <Navbar
        tenantName={activeTenant?.tenant_name}
        role={storedRole || activeTenant?.role}
      />
      <main className="mx-auto max-w-2xl px-4 py-8">
        {!mounted ? (
          <div className="p-6 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : !tenantId ? (
          <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-6 text-center">
            <p className="text-slate-300">Profilinizi düzenlemek için oturum açın.</p>
            <Link
              href="/login"
              className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              Giriş Yap
            </Link>
          </div>
        ) : (
          <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6 shadow-xl">
            <h1 className="font-display text-xl font-bold text-white">Profilim</h1>
            <p className="mt-1 text-xs text-slate-400">
              Kullanıcı adı: <span className="font-mono-tabular text-emerald-400">{profile?.username}</span>
            </p>

            {feedback && (
              <div
                className={`mt-4 rounded-lg border p-3 text-sm ${
                  feedback.type === "ok"
                    ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                    : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                }`}
              >
                {feedback.msg}
              </div>
            )}

            <form onSubmit={handleSave} className="mt-5 space-y-4 text-sm">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-slate-300">Ad</label>
                  <input
                    type="text"
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300">Soyad</label>
                  <input
                    type="text"
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-slate-300">E-posta</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                  />
                </div>
                {profile?.has_member_profile && (
                  <div>
                    <label className="block text-xs font-medium text-slate-300">Telefon</label>
                    <input
                      type="text"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                    />
                  </div>
                )}
              </div>

              {profile?.has_trainer_profile && (
                <>
                  <div>
                    <label className="block text-xs font-medium text-slate-300">
                      Uzmanlık Alanları (PT / Eğitmen)
                    </label>
                    <input
                      type="text"
                      value={specialties}
                      onChange={(e) => setSpecialties(e.target.value)}
                      placeholder="Örn: Hipertrofi, Fonksiyonel Antrenman, Pilates"
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300">
                      Biyografi & Sertifikalar
                    </label>
                    <textarea
                      rows={3}
                      value={bio}
                      onChange={(e) => setBio(e.target.value)}
                      placeholder="Eğitmenlik deneyiminiz ve sertifikalarınız..."
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                    />
                  </div>
                </>
              )}

              <button
                type="submit"
                className="rounded-lg bg-emerald-500 px-5 py-2.5 text-xs font-bold text-slate-950 hover:bg-emerald-400"
              >
                Profili Güncelle
              </button>
            </form>
          </section>
        )}
      </main>
    </div>
  );
}
