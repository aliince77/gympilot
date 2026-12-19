"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  ApiError,
  AuthMeResponse,
  Branch,
  Exercise,
  getStoredAuth,
  GroupClassSession,
  MemberRecord,
  ProgressMeasurement,
  TrainerProfileRecord,
  WorkoutProgram,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

export default function CoachPage() {
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [programs, setPrograms] = useState<WorkoutProgram[]>([]);
  const [classes, setClasses] = useState<GroupClassSession[]>([]);
  const [progressList, setProgressList] = useState<ProgressMeasurement[]>([]);
  const [members, setMembers] = useState<MemberRecord[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [trainers, setTrainers] = useState<TrainerProfileRecord[]>([]);
  const [exName, setExName] = useState("");
  const [muscleGroup, setMuscleGroup] = useState("chest");
  const [progMemberId, setProgMemberId] = useState("");
  const [progTitle, setProgTitle] = useState("");
  const [progExerciseId, setProgExerciseId] = useState("");
  const [progDay, setProgDay] = useState(1);
  const [clsTitle, setClsTitle] = useState("");
  const [clsDate, setClsDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [clsBranchId, setClsBranchId] = useState("");
  const [clsTrainerId, setClsTrainerId] = useState("");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const loadCoachData = useCallback(async () => {
    const { token, tenantId } = getStoredAuth();
    if (!token || !tenantId) return;
    try {
      const [meData, exData, progData, clsData, prgData, mData, bData, tData] = await Promise.all([
        apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null }),
        apiFetch<{ results?: Exercise[] } | Exercise[]>("/workouts/exercises/"),
        apiFetch<WorkoutProgram[]>("/workouts/programs/"),
        apiFetch<{ results?: GroupClassSession[] } | GroupClassSession[]>("/trainers/classes/"),
        apiFetch<{ results?: ProgressMeasurement[] } | ProgressMeasurement[]>(
          "/workouts/progress/"
        ),
        apiFetch<{ results?: MemberRecord[] } | MemberRecord[]>("/members/").catch(() => []),
        apiFetch<{ results?: Branch[] } | Branch[]>("/branches/").catch(() => []),
        apiFetch<{ results?: TrainerProfileRecord[] } | TrainerProfileRecord[]>(
          "/trainers/profiles/"
        ).catch(() => []),
      ]);
      setMe(meData);
      const exList = Array.isArray(exData) ? exData : exData.results || [];
      setExercises(exList);
      if (exList.length > 0 && !progExerciseId) setProgExerciseId(exList[0].id);

      setPrograms(Array.isArray(progData) ? progData : []);
      setClasses(Array.isArray(clsData) ? clsData : clsData.results || []);
      setProgressList(Array.isArray(prgData) ? prgData : prgData.results || []);

      const mList = Array.isArray(mData) ? mData : mData.results || [];
      setMembers(mList);
      if (mList.length > 0 && !progMemberId) setProgMemberId(mList[0].id);

      const bList = Array.isArray(bData) ? bData : bData.results || [];
      setBranches(bList);
      if (bList.length > 0 && !clsBranchId) setClsBranchId(bList[0].id);

      const tList = Array.isArray(tData) ? tData : tData.results || [];
      setTrainers(tList);
      if (tList.length > 0 && !clsTrainerId) setClsTrainerId(tList[0].id);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Eğitmen verileri yüklenemedi.",
      });
    }
  }, [clsBranchId, clsTrainerId, progExerciseId, progMemberId]);

  useEffect(() => {
    const { tenantId: storedTenant } = getStoredAuth();
    setTenantId(storedTenant);
    setMounted(true);
    loadCoachData();
  }, [loadCoachData]);

  const handleCreateExercise = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!exName.trim()) return;
    setFeedback(null);
    try {
      await apiFetch("/workouts/exercises/", {
        method: "POST",
        body: JSON.stringify({ name: exName.trim(), muscle_group: muscleGroup }),
      });
      setExName("");
      setFeedback({ type: "ok", msg: "Egzersiz kütüphaneye eklendi." });
      await loadCoachData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Egzersiz eklenemedi.",
      });
    }
  };

  const handleAssignProgram = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!progMemberId || !progTitle.trim() || !progExerciseId) return;
    setFeedback(null);
    try {
      await apiFetch("/workouts/programs/", {
        method: "POST",
        body: JSON.stringify({
          member_id: progMemberId,
          title: progTitle.trim(),
          start_date: new Date().toISOString().slice(0, 10),
          items: [
            { exercise_id: progExerciseId, day_of_week: progDay, sets: 3, reps: "10-12" },
          ],
        }),
      });
      setProgTitle("");
      setFeedback({ type: "ok", msg: "Antrenman programı sporcuya atandı." });
      await loadCoachData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Program atanamadı.",
      });
    }
  };

  const handleCreateClass = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!clsBranchId || !clsTrainerId || !clsTitle.trim()) return;
    setFeedback(null);
    try {
      await apiFetch("/trainers/classes/", {
        method: "POST",
        body: JSON.stringify({
          branch: clsBranchId,
          instructor: clsTrainerId,
          title: clsTitle.trim(),
          class_date: clsDate,
          start_time: "19:00:00",
          end_time: "20:00:00",
          max_capacity: 20,
        }),
      });
      setClsTitle("");
      setFeedback({ type: "ok", msg: "Grup dersi oluşturuldu." });
      await loadCoachData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Grup dersi oluşturulamadı.",
      });
    }
  };

  const activeTenant = me?.tenants.find((t) => t.tenant_id === tenantId);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Navbar tenantName={activeTenant?.tenant_name} role={activeTenant?.role} />
      <main className="mx-auto max-w-6xl px-4 py-8">
        {!mounted ? (
          <div className="p-6 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : !tenantId ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-center">
            <p className="text-slate-300">Eğitmen çalışma alanını görmek için oturum açın.</p>
            <Link
              href="/login"
              className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              Giriş Yap
            </Link>
          </div>
        ) : (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-white">GymPilot Coach</h1>
              <p className="text-sm text-slate-400">
                Egzersiz kütüphanesi, atanan programlar, grup dersleri ve izinli sporcu ölçümleri
              </p>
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

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Egzersiz Kütüphanesi</h2>
                <form onSubmit={handleCreateExercise} className="mt-4 flex flex-wrap gap-2">
                  <input
                    type="text"
                    value={exName}
                    onChange={(e) => setExName(e.target.value)}
                    placeholder="Örn: Barbell Squat"
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  />
                  <select
                    value={muscleGroup}
                    onChange={(e) => setMuscleGroup(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  >
                    <option value="chest">Göğüs</option>
                    <option value="back">Sırt</option>
                    <option value="legs">Bacak</option>
                    <option value="shoulders">Omuz</option>
                    <option value="arms">Kol</option>
                    <option value="core">Karın</option>
                    <option value="cardio">Kardiyo</option>
                  </select>
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    Ekle
                  </button>
                </form>

                <ul className="mt-4 space-y-2 text-sm">
                  {exercises.length === 0 ? (
                    <li className="text-slate-400">Henüz egzersiz eklenmemiş.</li>
                  ) : (
                    exercises.map((ex) => (
                      <li
                        key={ex.id}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2"
                      >
                        <span className="font-medium text-white">{ex.name}</span>
                        <span className="text-xs text-slate-400">{ex.muscle_group}</span>
                      </li>
                    ))
                  )}
                </ul>
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Grup Dersleri</h2>
                {trainers.length > 0 && branches.length > 0 && (
                  <form onSubmit={handleCreateClass} className="mt-3 flex flex-wrap gap-2 text-xs">
                    <input
                      type="text"
                      value={clsTitle}
                      onChange={(e) => setClsTitle(e.target.value)}
                      placeholder="Ders adı (örn: Akşam Pilates)"
                      className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                    />
                    <input
                      type="date"
                      value={clsDate}
                      onChange={(e) => setClsDate(e.target.value)}
                      className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-white"
                    />
                    <button
                      type="submit"
                      className="rounded-lg bg-emerald-500 px-3 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                    >
                      Ders Aç
                    </button>
                  </form>
                )}
                <div className="mt-4 space-y-2 text-sm">
                  {classes.length === 0 ? (
                    <p className="text-slate-400">Planlanmış grup dersi yok.</p>
                  ) : (
                    classes.map((cls) => (
                      <div
                        key={cls.id}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2"
                      >
                        <div>
                          <div className="font-medium text-white">{cls.title}</div>
                          <div className="text-xs text-slate-400">
                            {cls.class_date} • {cls.start_time.slice(0, 5)}–{cls.end_time.slice(0, 5)}
                          </div>
                        </div>
                        <span className="text-xs font-medium text-emerald-400">
                          {cls.enrolled_count} / {cls.max_capacity}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </section>
            </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Atanan Programlar</h2>
                {members.length > 0 && exercises.length > 0 && (
                  <form onSubmit={handleAssignProgram} className="mt-3 space-y-2 text-xs">
                    <div className="flex gap-2">
                      <select
                        value={progMemberId}
                        onChange={(e) => setProgMemberId(e.target.value)}
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                      >
                        {members.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.first_name} {m.last_name}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={progTitle}
                        onChange={(e) => setProgTitle(e.target.value)}
                        placeholder="Program başlığı"
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                      />
                    </div>
                    <div className="flex gap-2">
                      <select
                        value={progExerciseId}
                        onChange={(e) => setProgExerciseId(e.target.value)}
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                      >
                        {exercises.map((ex) => (
                          <option key={ex.id} value={ex.id}>
                            {ex.name}
                          </option>
                        ))}
                      </select>
                      <select
                        value={progDay}
                        onChange={(e) => setProgDay(Number(e.target.value))}
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-white"
                      >
                        <option value={1}>Pazartesi</option>
                        <option value={2}>Salı</option>
                        <option value={3}>Çarşamba</option>
                        <option value={4}>Perşembe</option>
                        <option value={5}>Cuma</option>
                      </select>
                      <button
                        type="submit"
                        className="rounded-lg bg-emerald-500 px-3 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                      >
                        Program Ata
                      </button>
                    </div>
                  </form>
                )}
                <div className="mt-4 space-y-2 text-sm">
                  {programs.length === 0 ? (
                    <p className="text-slate-400">Henüz atanmış program yok.</p>
                  ) : (
                    programs.map((p) => (
                      <div
                        key={p.id}
                        className="rounded-lg border border-slate-800 bg-slate-950 p-3"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-white">{p.title}</span>
                          <span className="text-xs text-slate-400">v{p.version}</span>
                        </div>
                        <div className="mt-1 text-xs text-slate-400">
                          {p.items.length} hareket • Başlangıç: {p.start_date}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">
                  Paylaşılan Sporcu Ölçümleri
                </h2>
                <p className="text-xs text-slate-400">
                  Gizlilik gereği yalnızca üyenin paylaşıma açtığı ölçümler listelenir.
                </p>
                <div className="mt-4 space-y-2 text-sm">
                  {progressList.length === 0 ? (
                    <p className="text-slate-400">Paylaşılan ölçüm kaydı yok.</p>
                  ) : (
                    progressList.map((pr) => (
                      <div
                        key={pr.id}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2"
                      >
                        <span className="text-slate-300">{pr.measured_date}</span>
                        <span className="font-semibold text-emerald-400">{pr.weight_kg} kg</span>
                      </div>
                    ))
                  )}
                </div>
              </section>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
