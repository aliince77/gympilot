"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  apiFetch,
  ApiError,
  AuthMeResponse,
  Branch,
  BusinessKpiResponse,
  formatTRY,
  getStoredAuth,
  InactiveMemberItem,
  MemberLedgerResponse,
  MemberRecord,
  MembershipPlanRecord,
  OccupancyStatus,
  ProductRecord,
  TimeSlot,
} from "@/lib/api";
import { Navbar } from "@/components/Navbar";

export default function BusinessPage() {
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [selectedBranchId, setSelectedBranchId] = useState<string>("");
  const [occupancy, setOccupancy] = useState<OccupancyStatus | null>(null);
  const [kpiData, setKpiData] = useState<BusinessKpiResponse | null>(null);
  const [slots, setSlots] = useState<TimeSlot[]>([]);
  const [members, setMembers] = useState<MemberRecord[]>([]);
  const [plans, setPlans] = useState<MembershipPlanRecord[]>([]);
  const [products, setProducts] = useState<ProductRecord[]>([]);
  const [inactiveMembers, setInactiveMembers] = useState<InactiveMemberItem[]>([]);
  const [selectedLedger, setSelectedLedger] = useState<MemberLedgerResponse | null>(null);
  const [walletBalance, setWalletBalance] = useState<string | null>(null);
  const [prodName, setProdName] = useState("");
  const [prodPrice, setProdPrice] = useState("");
  const [prodStock, setProdStock] = useState("10");
  const [posProductId, setPosProductId] = useState("");
  const [posSource, setPosSource] = useState("pos");
  const [topupAmount, setTopupAmount] = useState("100");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [qrInput, setQrInput] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [phone, setPhone] = useState("");
  const [payMemberId, setPayMemberId] = useState("");
  const [payPlanId, setPayPlanId] = useState("");
  const [payAmount, setPayAmount] = useState("");
  const [payMethod, setPayMethod] = useState("pos");
  const [slotStart, setSlotStart] = useState("10:00");
  const [slotEnd, setSlotEnd] = useState("11:00");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const loadData = useCallback(async () => {
    const { token, tenantId } = getStoredAuth();
    if (!token || !tenantId) return;
    try {
      const [meData, branchList, memberList, planList, prodList] = await Promise.all([
        apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null }),
        apiFetch<{ results?: Branch[] } | Branch[]>("/branches/"),
        apiFetch<{ results?: MemberRecord[] } | MemberRecord[]>("/members/").catch(() => []),
        apiFetch<{ results?: MembershipPlanRecord[] } | MembershipPlanRecord[]>(
          "/memberships/plans/"
        ).catch(() => []),
        apiFetch<{ results?: ProductRecord[] } | ProductRecord[]>("/billing/products/").catch(
          () => []
        ),
      ]);
      setMe(meData);
      const list = Array.isArray(branchList) ? branchList : branchList.results || [];
      setBranches(list);
      if (list.length > 0 && !selectedBranchId) {
        setSelectedBranchId(list[0].id);
      }
      const mList = Array.isArray(memberList) ? memberList : memberList.results || [];
      setMembers(mList);
      if (mList.length > 0 && !payMemberId) setPayMemberId(mList[0].id);

      const pList = Array.isArray(planList) ? planList : planList.results || [];
      setPlans(pList);
      if (pList.length > 0 && !payPlanId) setPayPlanId(pList[0].id);

      const prList = Array.isArray(prodList) ? prodList : prodList.results || [];
      setProducts(prList);
      if (prList.length > 0 && !posProductId) setPosProductId(prList[0].id);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Veriler yüklenemedi.",
      });
    }
  }, [selectedBranchId]);

  useEffect(() => {
    const { tenantId: storedTenant } = getStoredAuth();
    setTenantId(storedTenant);
    setMounted(true);
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!selectedBranchId) return;
    const fetchBranchDetails = async () => {
      try {
        const [occ, slotData, kpi, retData] = await Promise.all([
          apiFetch<OccupancyStatus>(`/attendance/branches/${selectedBranchId}/occupancy/`),
          apiFetch<{ results?: TimeSlot[] } | TimeSlot[]>(
            `/booking/branches/${selectedBranchId}/slots/?date=${date}`
          ),
          apiFetch<BusinessKpiResponse>(
            `/analytics/business-kpis/?branch_id=${selectedBranchId}&date=${date}`
          ).catch(() => null),
          apiFetch<{ members: InactiveMemberItem[] }>(
            `/analytics/retention/inactive-members/?days=14&branch_id=${selectedBranchId}`
          ).catch(() => ({ members: [] })),
        ]);
        setOccupancy(occ);
        setSlots(Array.isArray(slotData) ? slotData : slotData.results || []);
        setKpiData(kpi);
        setInactiveMembers(retData?.members || []);
      } catch (err) {
        setFeedback({
          type: "err",
          msg: err instanceof ApiError ? err.message : "Şube detayları alınamadı.",
        });
      }
    };
    fetchBranchDetails();
  }, [selectedBranchId, date]);

  const handleQrCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBranchId || !qrInput.trim()) return;
    setFeedback(null);
    try {
      await apiFetch("/attendance/check-in/", {
        method: "POST",
        body: JSON.stringify({ branch_id: selectedBranchId, qr_token: qrInput.trim() }),
      });
      setQrInput("");
      setFeedback({ type: "ok", msg: "Üye girişi (QR Check-in) onaylandı." });
      const occ = await apiFetch<OccupancyStatus>(
        `/attendance/branches/${selectedBranchId}/occupancy/`
      );
      setOccupancy(occ);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? `${err.code}: ${err.message}` : "Giriş başarısız.",
      });
    }
  };

  const handleCreateMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      await apiFetch("/members/", {
        method: "POST",
        body: JSON.stringify({ first_name: firstName, last_name: lastName, phone }),
      });
      setFirstName("");
      setLastName("");
      setPhone("");
      setFeedback({ type: "ok", msg: "Yeni üye kaydı oluşturuldu." });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? `${err.code}: ${err.message}` : "Üye eklenemedi.",
      });
    }
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payMemberId || !payAmount) return;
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
          member_id: payMemberId,
          amount: payAmount,
          method: payMethod,
        }),
      });
      setPayAmount("");
      setFeedback({ type: "ok", msg: "Tahsilat cari deftere kaydedildi." });
      const ledger = await apiFetch<MemberLedgerResponse>(
        `/billing/members/${payMemberId}/ledger/`
      );
      setSelectedLedger(ledger);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Tahsilat kaydedilemedi.",
      });
    }
  };

  const handleAssignMembership = async () => {
    if (!payMemberId || !payPlanId) return;
    setFeedback(null);
    try {
      await apiFetch("/memberships/", {
        method: "POST",
        body: JSON.stringify({
          member: payMemberId,
          plan: payPlanId,
          branch: selectedBranchId || null,
          start_date: date,
        }),
      });
      setFeedback({ type: "ok", msg: "Üyelik başlatıldı ve borç cari deftere işlendi." });
      const ledger = await apiFetch<MemberLedgerResponse>(
        `/billing/members/${payMemberId}/ledger/`
      );
      setSelectedLedger(ledger);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Üyelik başlatılamadı.",
      });
    }
  };

  const handleInspectLedger = async (memberId: string) => {
    try {
      const ledger = await apiFetch<MemberLedgerResponse>(`/billing/members/${memberId}/ledger/`);
      setSelectedLedger(ledger);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Cari hesap alınamadı.",
      });
    }
  };

  const handleCreateSlot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBranchId) return;
    setFeedback(null);
    const activeBranch = branches.find((b) => b.id === selectedBranchId);
    try {
      await apiFetch(`/booking/branches/${selectedBranchId}/slots/`, {
        method: "POST",
        body: JSON.stringify({
          branch: selectedBranchId,
          slot_date: date,
          start_time: `${slotStart}:00`,
          end_time: `${slotEnd}:00`,
          max_capacity: activeBranch?.max_capacity || 60,
        }),
      });
      setFeedback({ type: "ok", msg: "Yeni zaman dilimi eklendi." });
      const slotData = await apiFetch<{ results?: TimeSlot[] } | TimeSlot[]>(
        `/booking/branches/${selectedBranchId}/slots/?date=${date}`
      );
      setSlots(Array.isArray(slotData) ? slotData : slotData.results || []);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Zaman dilimi eklenemedi.",
      });
    }
  };

  const handleRetentionNudge = async (memberId: string, fullName: string) => {
    setFeedback(null);
    try {
      const res = await apiFetch<{ sent: boolean }>("/analytics/retention/nudge/", {
        method: "POST",
        body: JSON.stringify({ member_id: memberId }),
      });
      setFeedback({
        type: "ok",
        msg: res.sent
          ? `${fullName} için 'Sizi Özledik' bildirimi gönderildi.`
          : `${fullName} için bugün zaten hatırlatma gönderilmiş.`,
      });
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Bildirim gönderilemedi.",
      });
    }
  };

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prodName.trim() || !prodPrice) return;
    setFeedback(null);
    try {
      await apiFetch("/billing/products/", {
        method: "POST",
        body: JSON.stringify({
          name: prodName.trim(),
          category: "drink",
          price: prodPrice,
          stock_quantity: Number(prodStock) || 0,
        }),
      });
      setProdName("");
      setProdPrice("");
      setFeedback({ type: "ok", msg: "Ürün kataloğa eklendi." });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Ürün eklenemedi.",
      });
    }
  };

  const handleWalletTopup = async () => {
    if (!payMemberId || !topupAmount) return;
    setFeedback(null);
    try {
      const idempotencyKey =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random()}`;
      const res = await apiFetch<{ wallet_balance: string }>("/billing/wallet/topup/", {
        method: "POST",
        idempotencyKey,
        body: JSON.stringify({ member_id: payMemberId, amount: topupAmount }),
      });
      setWalletBalance(res.wallet_balance);
      setFeedback({ type: "ok", msg: `E-Cüzdana ${topupAmount} TL yüklendi.` });
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Bakiye yüklenemedi.",
      });
    }
  };

  const handlePosSell = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payMemberId || !posProductId) return;
    setFeedback(null);
    try {
      const idempotencyKey =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random()}`;
      const res = await apiFetch<{
        product_name: string;
        total_amount: string;
        wallet_balance: string;
      }>("/billing/pos/sell/", {
        method: "POST",
        idempotencyKey,
        body: JSON.stringify({
          member_id: payMemberId,
          product_id: posProductId,
          quantity: 1,
          payment_source: posSource,
        }),
      });
      setWalletBalance(res.wallet_balance);
      setFeedback({
        type: "ok",
        msg: `POS Satışı tamamlandı: ${res.product_name} (${res.total_amount} TL)`,
      });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? `${err.code}: ${err.message}` : "POS satışı başarısız.",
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
            <p className="text-slate-300">İşletme panelini görüntülemek için oturum açın.</p>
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
                <h1 className="text-2xl font-bold text-white">GymPilot Business</h1>
                <p className="text-sm text-slate-400">
                  Şube kapasitesi, anlık doluluk ve QR giriş yönetimi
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
                      {b.name} (Kapasite: {b.max_capacity})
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

            {kpiData && (
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                  <div className="text-xs text-slate-400">Aktif Üyelik</div>
                  <div className="mt-1 text-2xl font-bold text-white">
                    {kpiData.kpis.active_memberships}
                  </div>
                  <div className="mt-1 text-xs text-amber-300">
                    7 günde bitecek: {kpiData.kpis.expiring_in_7_days}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                  <div className="text-xs text-slate-400">Bugünkü Giriş</div>
                  <div className="mt-1 text-2xl font-bold text-white">
                    {kpiData.kpis.today_checkins}
                  </div>
                  <div className="mt-1 text-xs text-slate-400">
                    Rezervasyon: {kpiData.kpis.today_confirmed_bookings}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                  <div className="text-xs text-slate-400">Günlük Tahsilat</div>
                  <div className="font-mono-tabular mt-1 text-2xl font-bold text-emerald-400">
                    {formatTRY(kpiData.kpis.today_revenue_collected)}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                  <div className="text-xs text-slate-400">Açık Bakım Bileti</div>
                  <div className="mt-1 text-2xl font-bold text-white">
                    {kpiData.kpis.open_maintenance_tickets}
                  </div>
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-white">Anlık Salon Doluluğu</h2>
                  {occupancy?.is_estimated && (
                    <span className="rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-300">
                      Tahmini (Auto-checkout: {occupancy.auto_checkout_count})
                    </span>
                  )}
                </div>
                <div className="mt-4 flex items-baseline gap-2">
                  <span className="text-4xl font-bold text-emerald-400">
                    {occupancy ? occupancy.current_inside : "—"}
                  </span>
                  <span className="text-sm text-slate-400">
                    / {occupancy ? occupancy.max_capacity : "—"} kişi içeride
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-400">
                  Giriş/çıkış kayıtlarından hesaplanır; rezervasyon sayısından ayrıdır.
                </p>
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Hızlı QR Check-in</h2>
                <form onSubmit={handleQrCheckIn} className="mt-4 flex gap-2">
                  <input
                    type="text"
                    value={qrInput}
                    onChange={(e) => setQrInput(e.target.value)}
                    placeholder="Tek kullanımlık QR token yapıştırın..."
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    Giriş Onayla
                  </button>
                </form>
              </section>
            </div>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-base font-semibold text-white">
                  Zaman Dilimleri ve Rezervasyon Kontenjanı ({date})
                </h2>
                <form onSubmit={handleCreateSlot} className="flex items-center gap-2 text-xs">
                  <input
                    type="time"
                    value={slotStart}
                    onChange={(e) => setSlotStart(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-white"
                  />
                  <span>–</span>
                  <input
                    type="time"
                    value={slotEnd}
                    onChange={(e) => setSlotEnd(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-white"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    + Slot Ekle
                  </button>
                </form>
              </div>
              {slots.length === 0 ? (
                <p className="mt-4 text-sm text-slate-400">
                  Seçili tarih için tanımlı zaman dilimi bulunamadı.
                </p>
              ) : (
                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {slots.map((s) => (
                    <div
                      key={s.id}
                      className="rounded-xl border border-slate-800 bg-slate-950 p-4"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">
                          {s.start_time.slice(0, 5)} – {s.end_time.slice(0, 5)}
                        </span>
                        <span className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-200">
                          {s.density_label}
                        </span>
                      </div>
                      <div className="mt-2 text-xs text-slate-400">
                        Rezervasyon: {s.reserved_count} / {s.max_capacity} • Açık Yer:{" "}
                        <strong className="text-emerald-400">{s.available_spots}</strong>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Member Registration + Billing & Ledger */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Yeni Üye Kaydı</h2>
                <form onSubmit={handleCreateMember} className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      type="text"
                      required
                      value={firstName}
                      onChange={(e) => setFirstName(e.target.value)}
                      placeholder="Ad"
                      className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    />
                    <input
                      type="text"
                      required
                      value={lastName}
                      onChange={(e) => setLastName(e.target.value)}
                      placeholder="Soyad"
                      className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    />
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      required
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="Telefon (+90555...)"
                      className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    />
                    <button
                      type="submit"
                      className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                    >
                      Üye Ekle
                    </button>
                  </div>
                </form>

                <div className="mt-5">
                  <div className="text-xs font-medium text-slate-400">
                    Kayıtlı Üyeler ({members.length}) — Cari incelemek için tıklayın
                  </div>
                  <div className="mt-2 max-h-40 space-y-1.5 overflow-y-auto">
                    {members.map((m) => (
                      <button
                        key={m.id}
                        type="button"
                        onClick={() => handleInspectLedger(m.id)}
                        className="flex w-full items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-left text-xs hover:border-emerald-500/40"
                      >
                        <span className="font-medium text-white">
                          {m.first_name} {m.last_name}
                        </span>
                        <span className="text-slate-400">{m.phone}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">
                  Paket Başlat & Tahsilat (Cari Defter)
                </h2>
                <div className="mt-4 space-y-3">
                  <select
                    value={payMemberId}
                    onChange={(e) => setPayMemberId(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                  >
                    {members.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.first_name} {m.last_name} ({m.phone})
                      </option>
                    ))}
                  </select>

                  <div className="flex gap-2">
                    <select
                      value={payPlanId}
                      onChange={(e) => setPayPlanId(e.target.value)}
                      className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    >
                      {plans.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name} — {formatTRY(p.price)}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={handleAssignMembership}
                      className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20"
                    >
                      Paket Başlat
                    </button>
                  </div>

                  <form onSubmit={handleRecordPayment} className="flex gap-2">
                    <input
                      type="number"
                      step="0.01"
                      value={payAmount}
                      onChange={(e) => setPayAmount(e.target.value)}
                      placeholder="Tahsilat (TL)"
                      className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                    />
                    <select
                      value={payMethod}
                      onChange={(e) => setPayMethod(e.target.value)}
                      className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
                    >
                      <option value="pos">POS</option>
                      <option value="cash">Nakit</option>
                      <option value="bank_transfer">Havale</option>
                    </select>
                    <button
                      type="submit"
                      className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                    >
                      Tahsilat Al
                    </button>
                  </form>
                </div>

                {selectedLedger && (
                  <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs">
                    <div className="flex items-center justify-between font-semibold">
                      <span className="text-slate-300">Seçili Üye Net Borç:</span>
                      <span className="font-mono-tabular text-emerald-400">
                        {formatTRY(selectedLedger.net_balance)}
                      </span>
                    </div>
                    <div className="mt-2 max-h-24 space-y-1 overflow-y-auto text-slate-400">
                      {selectedLedger.entries.map((ent) => (
                        <div key={ent.id} className="flex justify-between">
                          <span>{ent.description}</span>
                          <span className="font-mono-tabular">
                            {ent.direction === "debit" ? "+" : "-"}
                            {ent.amount}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>
            </div>

            {/* Retention Radar */}
            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-semibold text-white">
                    Kayıp Önleme Radarı (14+ Gün Gelmeyen Aktif Üyeler)
                  </h2>
                  <p className="text-xs text-slate-400">
                    Aktif paketi olup son 14 günde giriş yapmayan üyelerle proaktif iletişim kurun
                  </p>
                </div>
                <span className="rounded-md bg-amber-500/15 px-2.5 py-1 text-xs font-semibold text-amber-300">
                  {inactiveMembers.length} üye
                </span>
              </div>
              {inactiveMembers.length === 0 ? (
                <p className="mt-4 text-sm text-slate-400">
                  Şu an 14+ gündür gelmeyen aktif üye bulunmuyor.
                </p>
              ) : (
                <div className="mt-4 space-y-2">
                  {inactiveMembers.map((im) => (
                    <div
                      key={im.member_id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-white">
                          {im.full_name} ({im.phone})
                        </div>
                        <div className="text-slate-400">
                          Son girişten bu yana: {im.days_since_last_visit} gün • Üyelik bitiş:{" "}
                          {im.membership_end_date}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleRetentionNudge(im.member_id, im.full_name)}
                        className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 font-semibold text-emerald-300 hover:bg-emerald-500/20"
                      >
                        Sizi Özledik Gönder
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Mini POS & E-Wallet */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <h2 className="text-base font-semibold text-white">Mini POS Ürün Kataloğu</h2>
                <form onSubmit={handleCreateProduct} className="mt-4 flex flex-wrap gap-2 text-xs">
                  <input
                    type="text"
                    value={prodName}
                    onChange={(e) => setProdName(e.target.value)}
                    placeholder="Ürün (ör: Protein Shake)"
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                  />
                  <input
                    type="number"
                    step="0.01"
                    value={prodPrice}
                    onChange={(e) => setProdPrice(e.target.value)}
                    placeholder="Fiyat (TL)"
                    className="w-24 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                  />
                  <input
                    type="number"
                    value={prodStock}
                    onChange={(e) => setProdStock(e.target.value)}
                    placeholder="Stok"
                    className="w-20 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-3 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    + Ürün
                  </button>
                </form>

                <div className="mt-4 space-y-1.5 text-xs">
                  {products.length === 0 ? (
                    <p className="text-slate-400">Henüz ürün eklenmedi.</p>
                  ) : (
                    products.map((pr) => (
                      <div
                        key={pr.id}
                        className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2"
                      >
                        <span className="font-medium text-white">{pr.name}</span>
                        <span className="font-mono-tabular text-emerald-400">
                          {formatTRY(pr.price)} • Stok: {pr.stock_quantity}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </section>

              <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-white">Hızlı POS Satışı & E-Cüzdan</h2>
                  {walletBalance !== null && (
                    <span className="font-mono-tabular text-xs font-semibold text-emerald-400">
                      Cüzdan: {formatTRY(walletBalance)}
                    </span>
                  )}
                </div>
                <div className="mt-4 flex gap-2 text-xs">
                  <input
                    type="number"
                    value={topupAmount}
                    onChange={(e) => setTopupAmount(e.target.value)}
                    className="w-28 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                  />
                  <button
                    type="button"
                    onClick={handleWalletTopup}
                    className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 font-semibold text-emerald-300 hover:bg-emerald-500/20"
                  >
                    Seçili Üye E-Cüzdana Yükle
                  </button>
                </div>

                <form onSubmit={handlePosSell} className="mt-3 flex flex-wrap gap-2 text-xs">
                  <select
                    value={posProductId}
                    onChange={(e) => setPosProductId(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
                  >
                    {products.map((pr) => (
                      <option key={pr.id} value={pr.id}>
                        {pr.name} ({pr.price} TL)
                      </option>
                    ))}
                  </select>
                  <select
                    value={posSource}
                    onChange={(e) => setPosSource(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
                  >
                    <option value="pos">POS</option>
                    <option value="cash">Nakit</option>
                    <option value="wallet">E-Cüzdan</option>
                  </select>
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-500 px-4 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                  >
                    Satış Yap
                  </button>
                </form>
              </section>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
