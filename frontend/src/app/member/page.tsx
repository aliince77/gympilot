"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AiCoachResponse,
  apiFetch,
  ApiError,
  AuthMeResponse,
  Branch,
  DietPlan,
  formatTRY,
  getStoredAuth,
  GroupClassSession,
  MealSuggestionResponse,
  MyLedgerResponse,
  OccupancyStatus,
  ProgressMeasurement,
  ProgressPhotoRecord,
  QrTokenResponse,
  TimeSlot,
  WorkoutProgram,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

export default function MemberPage() {
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [selectedBranchId, setSelectedBranchId] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [slots, setSlots] = useState<TimeSlot[]>([]);
  const [occupancy, setOccupancy] = useState<OccupancyStatus | null>(null);
  const [qr, setQr] = useState<QrTokenResponse | null>(null);
  const [programs, setPrograms] = useState<WorkoutProgram[]>([]);
  const [classes, setClasses] = useState<GroupClassSession[]>([]);
  const [progressList, setProgressList] = useState<ProgressMeasurement[]>([]);
  const [progressPhotos, setProgressPhotos] = useState<ProgressPhotoRecord[]>([]);
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [photoCaption, setPhotoCaption] = useState("");
  const [photoPrivate, setPhotoPrivate] = useState(true);
  const [myLedger, setMyLedger] = useState<MyLedgerResponse | null>(null);
  const [payAmt, setPayAmt] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [isPrivate, setIsPrivate] = useState(true);
  const [aiQuestion, setAiQuestion] = useState("");
  const [aiResponse, setAiResponse] = useState<AiCoachResponse | null>(null);
  const [dietPlans, setDietPlans] = useState<DietPlan[]>([]);
  const [dietGoal, setDietGoal] = useState("fat_loss");
  const [dietPref, setDietPref] = useState("high_protein");
  const [dietAllergies, setDietAllergies] = useState("");
  const [mealSuggestion, setMealSuggestion] = useState<MealSuggestionResponse | null>(null);
  const [selectedMealName, setSelectedMealName] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const loadBase = useCallback(async () => {
    const { token, tenantId } = getStoredAuth();
    if (!token || !tenantId) return;
    try {
      const [meData, branchList, progData, clsData, prgData, dietData, photoData, ledgerData] = await Promise.all([
        apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null }),
        apiFetch<{ results?: Branch[] } | Branch[]>("/branches/"),
        apiFetch<WorkoutProgram[]>("/workouts/programs/"),
        apiFetch<{ results?: GroupClassSession[] } | GroupClassSession[]>("/trainers/classes/"),
        apiFetch<{ results?: ProgressMeasurement[] } | ProgressMeasurement[]>(
          "/workouts/progress/"
        ),
        apiFetch<DietPlan[]>("/nutrition/plans/").catch(() => []),
        apiFetch<{ results?: ProgressPhotoRecord[] } | ProgressPhotoRecord[]>(
          "/workouts/progress-photos/"
        ).catch(() => []),
        apiFetch<MyLedgerResponse>("/billing/my-ledger/").catch(() => null),
      ]);
      setMe(meData);
      const list = Array.isArray(branchList) ? branchList : branchList.results || [];
      setBranches(list);
      setPrograms(Array.isArray(progData) ? progData : []);
      setClasses(Array.isArray(clsData) ? clsData : clsData.results || []);
      setProgressList(Array.isArray(prgData) ? prgData : prgData.results || []);
      setDietPlans(Array.isArray(dietData) ? dietData : []);
      const phList = Array.isArray(photoData) ? photoData : photoData.results || [];
      setProgressPhotos(phList);
      setMyLedger(ledgerData);
      if (list.length > 0 && !selectedBranchId) setSelectedBranchId(list[0].id);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Bilgiler yüklenemedi.",
      });
    }
  }, [selectedBranchId]);

  useEffect(() => {
    const { tenantId: storedTenant } = getStoredAuth();
    setTenantId(storedTenant);
    setMounted(true);
    loadBase();
  }, [loadBase]);

  const refreshSlots = useCallback(async () => {
    if (!selectedBranchId) return;
    try {
      const [occ, slotData] = await Promise.all([
        apiFetch<OccupancyStatus>(`/attendance/branches/${selectedBranchId}/occupancy/`),
        apiFetch<{ results?: TimeSlot[] } | TimeSlot[]>(
          `/booking/branches/${selectedBranchId}/slots/?date=${date}`
        ),
      ]);
      setOccupancy(occ);
      setSlots(Array.isArray(slotData) ? slotData : slotData.results || []);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Saatler yüklenemedi.",
      });
    }
  }, [selectedBranchId, date]);

  useEffect(() => {
    refreshSlots();
  }, [refreshSlots]);

  const handleBook = async (slotId: string) => {
    setFeedback(null);
    try {
      await apiFetch("/booking/bookings/", {
        method: "POST",
        body: JSON.stringify({ time_slot_id: slotId }),
      });
      setFeedback({ type: "ok", msg: "Rezervasyonunuz onaylandı!" });
      await refreshSlots();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? `${err.code}: ${err.message}` : "Rezervasyon yapılamadı.",
      });
    }
  };

  const handleGenerateQr = async () => {
    setFeedback(null);
    try {
      const tokenRes = await apiFetch<QrTokenResponse>("/attendance/qr-token/", {
        method: "POST",
      });
      setQr(tokenRes);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "QR üretilemedi.",
      });
    }
  };

  const handleEnrollClass = async (classId: string) => {
    setFeedback(null);
    try {
      await apiFetch(`/trainers/classes/${classId}/enroll/`, { method: "POST" });
      setFeedback({ type: "ok", msg: "Grup dersine kaydınız alındı!" });
      await loadBase();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Derse kayıt olunamadı.",
      });
    }
  };

  const handleAddProgress = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!weightKg) return;
    setFeedback(null);
    try {
      await apiFetch("/workouts/progress/", {
        method: "POST",
        body: JSON.stringify({
          measured_date: new Date().toISOString().slice(0, 10),
          weight_kg: weightKg,
          is_private: isPrivate,
        }),
      });
      setWeightKg("");
      setFeedback({ type: "ok", msg: "Gelişim ölçümünüz kaydedildi." });
      await loadBase();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Ölçüm kaydedilemedi.",
      });
    }
  };

  const handleUploadProgressPhoto = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!photoFile) return;
    setFeedback(null);
    try {
      const formData = new FormData();
      formData.append("image", photoFile);
      formData.append("caption", photoCaption.trim());
      formData.append("is_private", String(photoPrivate));
      await apiFetch("/workouts/progress-photos/", {
        method: "POST",
        body: formData,
      });
      setPhotoFile(null);
      setPhotoCaption("");
      setFeedback({ type: "ok", msg: "Gelişim fotoğrafı tarih ve saatiyle kaydedildi." });
      await loadBase();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Fotoğraf yüklenemedi.",
      });
    }
  };

  const handleMemberOnlinePay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!myLedger || !payAmt) return;
    setFeedback(null);
    try {
      const idempotencyKey =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random()}`;
      await apiFetch("/billing/payments/", {
        method: "POST",
        idempotencyKey,
        body: JSON.stringify({
          member_id: myLedger.member_id,
          amount: payAmt,
          method: "online",
        }),
      });
      setPayAmt("");
      setFeedback({ type: "ok", msg: "Online ödemeniz onaylandı ve bakiyenize işlendi." });
      await loadBase();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Ödeme tamamlanamadı.",
      });
    }
  };

  const handleAskAiCoach = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aiQuestion.trim()) return;
    setFeedback(null);
    try {
      const res = await apiFetch<AiCoachResponse>("/analytics/ai-coach/", {
        method: "POST",
        body: JSON.stringify({ question: aiQuestion.trim() }),
      });
      setAiResponse(res);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "AI Coach yanıt veremedi.",
      });
    }
  };

  const handleGenerateDiet = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      const plan = await apiFetch<DietPlan>("/nutrition/generate/", {
        method: "POST",
        body: JSON.stringify({
          goal: dietGoal,
          diet_preference: dietPref,
          allergies: dietAllergies,
        }),
      });
      setDietPlans([plan, ...dietPlans.map((p) => ({ ...p, is_active: false }))]);
      setFeedback({ type: "ok", msg: "Kişisel beslenme planınız oluşturuldu!" });
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Diyet planı oluşturulamadı.",
      });
    }
  };

  const handleSuggestMeal = async (mealSlot: "Kahvaltı" | "Öğle" | "Akşam") => {
    setFeedback(null);
    setSelectedMealName(null);
    const excludeNames =
      mealSuggestion?.meal_slot === mealSlot
        ? mealSuggestion.suggestions.map((s) => s.name)
        : [];
    try {
      const res = await apiFetch<MealSuggestionResponse>("/nutrition/suggest-meal/", {
        method: "POST",
        body: JSON.stringify({ meal_slot: mealSlot, exclude_names: excludeNames }),
      });
      setMealSuggestion(res);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Menü önerisi alınamadı.",
      });
    }
  };

  const handleSelectMeal = async (
    mealSlot: string,
    mealName: string,
    estimatedCalories: number
  ) => {
    setFeedback(null);
    try {
      const updatedPlan = await apiFetch<DietPlan>("/nutrition/select-meal/", {
        method: "POST",
        body: JSON.stringify({
          meal_slot: mealSlot,
          meal_name: mealName,
          estimated_calories: estimatedCalories,
        }),
      });
      setSelectedMealName(mealName);
      setDietPlans([updatedPlan, ...dietPlans.filter((p) => p.id !== updatedPlan.id)]);
      setFeedback({
        type: "ok",
        msg: `${mealSlot} öğünü için seçiminiz planınıza kaydedildi!`,
      });
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Menü seçimi kaydedilemedi.",
      });
    }
  };

  const activeTenant = me?.tenants.find((t) => t.tenant_id === tenantId);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar tenantName={activeTenant?.tenant_name} role={activeTenant?.role} />
      <main className="mx-auto max-w-4xl px-4 py-8">
        {!mounted ? (
          <div className="p-6 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : !tenantId ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-center">
            <p className="text-slate-300">Üye ekranını görmek için oturum açın.</p>
            <Link
              href="/login"
              className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              Giriş Yap
            </Link>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold text-white">GymPilot Member</h1>
                <p className="text-sm text-slate-400">
                  Yoğunluğu gör, uygun saate rezervasyon yap, QR ile giriş yap
                </p>
              </div>
              <div className="flex items-center gap-3">
                <select
                  value={selectedBranchId}
                  onChange={(e) => setSelectedBranchId(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                >
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name}
                    </option>
                  ))}
                </select>
                <input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                />
              </div>
            </div>

            {feedback && (
              <div
                className={`rounded-lg border p-3 text-sm ${
                  feedback.type === "ok"
                    ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                    : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                }`}
              >
                {feedback.msg}
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="text-xs font-medium text-slate-400">Şu An Salonda</div>
                <div className="mt-1 text-2xl font-bold text-emerald-400">
                  {occupancy ? `${occupancy.current_inside} / ${occupancy.max_capacity}` : "—"}
                </div>
                {occupancy?.is_estimated && (
                  <div className="mt-1 text-xs text-amber-300">
                    * Tahmini doluluk (otomatik çıkış kayıtları dahil)
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                <div className="flex items-center justify-between">
                  <div className="text-xs font-medium text-slate-400">Dijital Giriş Kartı</div>
                  <button
                    onClick={handleGenerateQr}
                    className="rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    QR Üret (45 sn)
                  </button>
                </div>
                {qr ? (
                  <div className="mt-3 rounded-lg border border-emerald-500/30 bg-slate-950 p-2.5 font-mono text-xs text-emerald-300 break-all">
                    {qr.qr_token}
                  </div>
                ) : (
                  <div className="mt-3 text-xs text-slate-500">
                    Turnike / resepsiyon girişi için tek kullanımlık kod üretin.
                  </div>
                )}
              </div>
            </div>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-base font-semibold text-white">Uygun Antrenman Saatleri</h2>
              {slots.length === 0 ? (
                <p className="mt-4 text-sm text-slate-400">
                  Bu tarih için rezervasyona açık zaman dilimi yok.
                </p>
              ) : (
                <div className="mt-4 space-y-3">
                  {slots.map((s) => (
                    <div
                      key={s.id}
                      className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950 p-4"
                    >
                      <div>
                        <div className="font-semibold text-white">
                          {s.start_time.slice(0, 5)} – {s.end_time.slice(0, 5)}
                        </div>
                        <div className="mt-0.5 text-xs text-slate-400">
                          Yoğunluk: <span className="text-slate-200">{s.density_label}</span> •{" "}
                          Kalan kontenjan:{" "}
                          <span className="text-emerald-400">{s.available_spots}</span>
                        </div>
                      </div>
                      <button
                        onClick={() => handleBook(s.id)}
                        disabled={s.available_spots <= 0}
                        className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:bg-slate-800 disabled:text-slate-500"
                      >
                        {s.available_spots > 0 ? "Rezervasyon Yap" : "Dolu"}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Antrenman Programım</h2>
                {programs.length === 0 ? (
                  <p className="mt-3 text-sm text-slate-400">Size atanmış program henüz yok.</p>
                ) : (
                  <div className="mt-3 space-y-3">
                    {programs.map((p) => (
                      <div key={p.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3">
                        <div className="font-semibold text-white">
                          {p.title} <span className="text-xs text-slate-400">(v{p.version})</span>
                        </div>
                        <ul className="mt-2 space-y-1 text-xs text-slate-300">
                          {p.items.map((item) => (
                            <li key={item.id}>
                              Gün {item.day_of_week}: {item.exercise_name} — {item.sets}x{item.reps}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Grup Dersleri</h2>
                {classes.length === 0 ? (
                  <p className="mt-3 text-sm text-slate-400">Yaklaşan grup dersi yok.</p>
                ) : (
                  <div className="mt-3 space-y-2">
                    {classes.map((cls) => (
                      <div
                        key={cls.id}
                        className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950 p-3"
                      >
                        <div>
                          <div className="text-sm font-medium text-white">{cls.title}</div>
                          <div className="text-xs text-slate-400">
                            {cls.class_date} • {cls.start_time.slice(0, 5)} ({cls.enrolled_count}/
                            {cls.max_capacity})
                          </div>
                        </div>
                        <button
                          onClick={() => handleEnrollClass(cls.id)}
                          disabled={cls.enrolled_count >= cls.max_capacity}
                          className="rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 disabled:bg-slate-800 disabled:text-slate-500"
                        >
                          Katıl
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-base font-semibold text-white">Gelişim Takibim (Kilo)</h2>
              <form onSubmit={handleAddProgress} className="mt-3 flex flex-wrap items-center gap-3">
                <input
                  type="number"
                  step="0.1"
                  value={weightKg}
                  onChange={(e) => setWeightKg(e.target.value)}
                  placeholder="Kilo (kg)"
                  className="w-36 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                />
                <label className="flex items-center gap-2 text-xs text-slate-300">
                  <input
                    type="checkbox"
                    checked={isPrivate}
                    onChange={(e) => setIsPrivate(e.target.checked)}
                  />
                  Özel (Eğitmenlerden gizle)
                </label>
                <button
                  type="submit"
                  className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  Ölçüm Ekle
                </button>
              </form>
              {progressList.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-2">
                  {progressList.map((pr) => (
                    <span
                      key={pr.id}
                      className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 text-xs text-slate-300"
                    >
                      {pr.measured_date}: <strong className="text-emerald-400">{pr.weight_kg} kg</strong>{" "}
                      {pr.is_private ? "🔒" : "👁️"}
                    </span>
                  ))}
                </div>
              )}
            </section>

            {/* Step-by-Step Progress Photos with Date & Time */}
            <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
              <h2 className="text-base font-semibold text-white">
                Gelişim Fotoğraflarım (Tarih & Saatli)
              </h2>
              <p className="text-xs text-slate-400">
                Fiziksel değişiminizi tarih ve saat bilgisiyle aşama aşama kaydedin.
              </p>
              <form onSubmit={handleUploadProgressPhoto} className="mt-4 flex flex-wrap items-center gap-3">
                <input
                  type="file"
                  accept="image/*"
                  onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
                  className="rounded-lg border border-slate-700 bg-[#060913] px-3 py-1.5 text-xs text-slate-300 file:mr-2 file:rounded file:border-0 file:bg-emerald-500/20 file:px-2.5 file:py-1 file:text-xs file:font-semibold file:text-emerald-300"
                />
                <input
                  type="text"
                  value={photoCaption}
                  onChange={(e) => setPhotoCaption(e.target.value)}
                  placeholder="Aşama notu (ör: 1. Ay Başlangıç)"
                  className="flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs text-white"
                />
                <label className="flex items-center gap-1.5 text-xs text-slate-300">
                  <input
                    type="checkbox"
                    checked={photoPrivate}
                    onChange={(e) => setPhotoPrivate(e.target.checked)}
                  />
                  Özel 🔒
                </label>
                <button
                  type="submit"
                  disabled={!photoFile}
                  className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-40"
                >
                  Fotoğraf Ekle
                </button>
              </form>

              {progressPhotos.length > 0 && (
                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {progressPhotos.map((ph) => (
                    <div
                      key={ph.id}
                      className="overflow-hidden rounded-xl border border-slate-800 bg-[#060913]"
                    >
                      <img
                        src={ph.image_url}
                        alt={ph.caption || "Gelişim fotoğrafı"}
                        className="h-44 w-full object-cover"
                      />
                      <div className="p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-white">
                            {ph.caption || "Gelişim Kaydı"}
                          </span>
                          <span>{ph.is_private ? "🔒" : "👁️"}</span>
                        </div>
                        <div className="font-mono-tabular mt-1 text-[11px] text-emerald-400">
                          {new Date(ph.taken_at).toLocaleString("tr-TR")}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Member Self-Service Payments & Wallet */}
            {myLedger && (
              <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-base font-semibold text-white">
                      Ödemelerim & Online Tahsilat
                    </h2>
                    <p className="text-xs text-slate-400">
                      Kalan borcunuzu güvenli online ödeme ile doğrudan uygulama içinden ödeyin.
                    </p>
                  </div>
                  <div className="flex items-center gap-4 text-xs">
                    <div>
                      <span className="text-slate-400">E-Cüzdan: </span>
                      <strong className="font-mono-tabular text-emerald-400">
                        {formatTRY(myLedger.wallet_balance)}
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-400">Kalan Borç: </span>
                      <strong className="font-mono-tabular text-amber-300">
                        {formatTRY(myLedger.net_balance)}
                      </strong>
                    </div>
                  </div>
                </div>

                <form onSubmit={handleMemberOnlinePay} className="mt-4 flex flex-wrap gap-2">
                  <input
                    type="number"
                    step="0.01"
                    min="1"
                    value={payAmt}
                    onChange={(e) => setPayAmt(e.target.value)}
                    placeholder="Ödenecek Tutar (TL)"
                    className="flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-5 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
                  >
                    Online Öde
                  </button>
                </form>

                {myLedger.entries.length > 0 && (
                  <div className="mt-4 max-h-40 space-y-1.5 overflow-y-auto text-xs">
                    {myLedger.entries.slice(0, 6).map((ent) => (
                      <div
                        key={ent.id}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#060913] px-3 py-2"
                      >
                        <div>
                          <div className="text-slate-200">{ent.description}</div>
                          <div className="font-mono-tabular text-[10px] text-slate-500">
                            {new Date(ent.created_at).toLocaleString("tr-TR")}
                          </div>
                        </div>
                        <span
                          className={`font-mono-tabular font-semibold ${
                            ent.direction === "debit" ? "text-amber-300" : "text-emerald-400"
                          }`}
                        >
                          {ent.direction === "debit" ? "+" : "-"}
                          {formatTRY(ent.amount)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}

            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-base font-semibold text-white">GymPilot AI Coach</h2>
              <p className="text-xs text-slate-400">
                Yalnızca kendi programınız, devamlılığınız ve sakin saatler hakkında soru sorun.
              </p>
              <form onSubmit={handleAskAiCoach} className="mt-3 flex gap-2">
                <input
                  type="text"
                  value={aiQuestion}
                  onChange={(e) => setAiQuestion(e.target.value)}
                  placeholder="Örn: Bugünkü antrenmanım nedir? veya Son 30 günlük devamlılığım?"
                  className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  Sor
                </button>
              </form>
              {aiResponse && (
                <div
                  className={`mt-4 rounded-xl border p-4 text-sm ${
                    aiResponse.blocked
                      ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
                      : "border-slate-800 bg-slate-950 text-slate-200"
                  }`}
                >
                  <p>{aiResponse.answer}</p>
                  {aiResponse.sources.length > 0 && (
                    <div className="mt-2 text-xs text-slate-400">
                      Kaynak: {aiResponse.sources.join(" • ")}
                    </div>
                  )}
                </div>
              )}
            </section>

            {/* Personalized Diet & Meal Suggestion Engine */}
            <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-white">
                    Kişiye Özel Diyet & Menü Motoru
                  </h2>
                  <p className="text-xs text-slate-400">
                    Hedefinize ve bugünkü antrenman programınıza göre akıllı beslenme önerileri
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => handleSuggestMeal("Kahvaltı")}
                    className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20"
                  >
                    Kahvaltı Ne Yesem?
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSuggestMeal("Öğle")}
                    className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20"
                  >
                    Öğle Ne Yesem?
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSuggestMeal("Akşam")}
                    className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20"
                  >
                    Akşam Ne Yesem?
                  </button>
                </div>
              </div>

              {mealSuggestion && (
                <div className="mt-4 rounded-xl border border-emerald-500/30 bg-[#060913] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-emerald-300">
                      {mealSuggestion.meal_slot} Menü Önerileri (~{mealSuggestion.target_calories} kcal)
                    </span>
                    <div className="flex items-center gap-2">
                      <span className="text-slate-400">
                        {mealSuggestion.is_training_day ? "Antrenman Günü" : "Dinlenme Günü"}
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          handleSuggestMeal(
                            mealSuggestion.meal_slot as "Kahvaltı" | "Öğle" | "Akşam"
                          )
                        }
                        className="rounded-md border border-slate-700 bg-[#0D1322] px-2 py-0.5 text-[11px] font-medium text-slate-200 hover:border-emerald-500/50"
                      >
                        ↻ Yeni Kombinasyon
                      </button>
                    </div>
                  </div>
                  <p className="mt-1 text-xs text-slate-300">{mealSuggestion.context_note}</p>
                  <ul className="mt-3 space-y-1.5 text-sm text-white">
                    {mealSuggestion.suggestions.map((s, idx) => {
                      const isChosen = selectedMealName === s.name;
                      return (
                        <li
                          key={idx}
                          className={`flex flex-wrap items-center justify-between gap-2 rounded-lg px-3 py-2 text-xs ${
                            isChosen
                              ? "border border-emerald-500/50 bg-emerald-500/10"
                              : "bg-[#141C2F]"
                          }`}
                        >
                          <div>
                            {s.name}{" "}
                            <span className="font-mono-tabular text-emerald-400">
                              (~{s.estimated_calories} kcal)
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() =>
                                handleSelectMeal(
                                  mealSuggestion.meal_slot,
                                  s.name,
                                  s.estimated_calories
                                )
                              }
                              className={`rounded-md px-2.5 py-1 text-[11px] font-semibold transition ${
                                isChosen
                                  ? "bg-emerald-500 text-slate-950"
                                  : "border border-emerald-500/40 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20"
                              }`}
                            >
                              {isChosen ? "Seçildi ✓" : "Bunu Seç"}
                            </button>
                            {s.youtube_url && (
                              <a
                                href={s.youtube_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1 rounded-md bg-rose-500/15 px-2.5 py-1 text-[11px] font-semibold text-rose-300 transition hover:bg-rose-500/25"
                              >
                                ▶ YouTube Tarif
                              </a>
                            )}
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                  <p className="mt-2 text-[11px] text-slate-500">{mealSuggestion.disclaimer}</p>
                </div>
              )}

              <form onSubmit={handleGenerateDiet} className="mt-4 flex flex-wrap gap-2">
                <select
                  value={dietGoal}
                  onChange={(e) => setDietGoal(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  <option value="fat_loss">Yağ Yakımı</option>
                  <option value="muscle_gain">Kas Gelişimi</option>
                  <option value="maintenance">Form Koruma</option>
                  <option value="performance">Performans</option>
                </select>
                <select
                  value={dietPref}
                  onChange={(e) => setDietPref(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  <option value="standard">Standart</option>
                  <option value="high_protein">Yüksek Protein</option>
                  <option value="vegetarian">Vejetaryen</option>
                  <option value="vegan">Vegan</option>
                  <option value="low_carb">Düşük Karbonhidrat</option>
                </select>
                <input
                  type="text"
                  value={dietAllergies}
                  onChange={(e) => setDietAllergies(e.target.value)}
                  placeholder="Alerjiler (örn: fıstık, laktoz)"
                  className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  Kişisel Plan Oluştur
                </button>
              </form>

              {dietPlans[0] && (
                <div className="mt-4 rounded-xl border border-slate-800 bg-[#060913] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-white">{dietPlans[0].title}</div>
                    <div className="font-mono-tabular text-xs text-emerald-400">
                      {dietPlans[0].daily_calories} kcal • P:{dietPlans[0].protein_g}g • K:
                      {dietPlans[0].carbs_g}g • Y:{dietPlans[0].fat_g}g • Su:{dietPlans[0].water_liters}L
                    </div>
                  </div>
                  <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {dietPlans[0].meals.map((m) => (
                      <div key={m.slot} className="rounded-lg bg-[#141C2F] p-2.5 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-emerald-300">
                            {m.slot} ({m.target_calories} kcal)
                          </span>
                          {m.youtube_url && (
                            <a
                              href={m.youtube_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[11px] font-semibold text-rose-300 hover:text-rose-200"
                            >
                              ▶ YouTube
                            </a>
                          )}
                        </div>
                        <div className="mt-0.5 text-slate-200">{m.name}</div>
                      </div>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">{dietPlans[0].disclaimer}</p>
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
