"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  API_BASE_URL,
  apiFetch,
  ApiError,
  AuditLogRecord,
  AuthMeResponse,
  BillingBalanceReport,
  Branch,
  BusinessKpiResponse,
  BusinessPeriodOverview,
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

type BusinessTab =
  | "dashboard"
  | "members"
  | "billing"
  | "slots"
  | "pos"
  | "retention"
  | "reports"
  | "settings";

export default function BusinessPage() {
  const [activeTab, setActiveTab] = useState<BusinessTab>("dashboard");
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [tenantId, setTenantId] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [selectedBranchId, setSelectedBranchId] = useState<string>("");
  const [occupancy, setOccupancy] = useState<OccupancyStatus | null>(null);
  const [kpiData, setKpiData] = useState<BusinessKpiResponse | null>(null);
  const [overviewData, setOverviewData] = useState<BusinessPeriodOverview | null>(null);
  const [period, setPeriod] = useState<"today" | "week" | "month" | "custom">("week");
  const [customStart, setCustomStart] = useState(() => new Date().toISOString().slice(0, 10));
  const [customEnd, setCustomEnd] = useState(() => new Date().toISOString().slice(0, 10));
  const [slots, setSlots] = useState<TimeSlot[]>([]);
  const [members, setMembers] = useState<MemberRecord[]>([]);
  const [plans, setPlans] = useState<MembershipPlanRecord[]>([]);
  const [products, setProducts] = useState<ProductRecord[]>([]);
  const [inactiveMembers, setInactiveMembers] = useState<InactiveMemberItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogRecord[]>([]);
  const [balanceReport, setBalanceReport] = useState<BillingBalanceReport | null>(null);
  const [reportType, setReportType] = useState<
    "balances" | "debtors" | "overdue" | "ledger_details"
  >("balances");
  const [reportPage, setReportPage] = useState(1);
  const [reportPageSize, setReportPageSize] = useState(10);
  const [reportTable, setReportTable] = useState<{
    title: string;
    headers: string[];
    rows: (string | number)[][];
  } | null>(null);
  const [selectedLedger, setSelectedLedger] = useState<MemberLedgerResponse | null>(null);
  const [walletBalance, setWalletBalance] = useState<string | null>(null);
  const [branchNameEdit, setBranchNameEdit] = useState("");
  const [branchCapEdit, setBranchCapEdit] = useState("60");
  const [branchAutoCheckoutEdit, setBranchAutoCheckoutEdit] = useState("120");
  const [importFile, setImportFile] = useState<File | null>(null);
  const [memberSearch, setMemberSearch] = useState("");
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
  const [prodName, setProdName] = useState("");
  const [prodPrice, setProdPrice] = useState("");
  const [prodStock, setProdStock] = useState("10");
  const [posProductId, setPosProductId] = useState("");
  const [posSource, setPosSource] = useState("pos");
  const [topupAmount, setTopupAmount] = useState("100");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const loadData = useCallback(async () => {
    const { token, tenantId: activeTenantId } = getStoredAuth();
    if (!token || !activeTenantId) return;
    try {
      const [meData, branchList, memberList, planList, prodList, auditRes, balRep] = await Promise.all([
        apiFetch<AuthMeResponse>("/auth/me/", { tenantId: null }),
        apiFetch<{ results?: Branch[] } | Branch[]>("/branches/"),
        apiFetch<{ results?: MemberRecord[] } | MemberRecord[]>("/members/").catch(() => []),
        apiFetch<{ results?: MembershipPlanRecord[] } | MembershipPlanRecord[]>(
          "/memberships/plans/"
        ).catch(() => []),
        apiFetch<{ results?: ProductRecord[] } | ProductRecord[]>("/billing/products/").catch(
          () => []
        ),
        apiFetch<{ results?: AuditLogRecord[] } | AuditLogRecord[]>("/audit/").catch(() => []),
        apiFetch<BillingBalanceReport>("/billing/reports/balances/").catch(() => null),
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

      const aList = Array.isArray(auditRes) ? auditRes : auditRes.results || [];
      setAuditLogs(aList);
      setBalanceReport(balRep);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Veriler yüklenemedi.",
      });
    }
  }, [payMemberId, payPlanId, posProductId, selectedBranchId]);

  useEffect(() => {
    const { tenantId: storedTenant } = getStoredAuth();
    setTenantId(storedTenant);
    setMounted(true);
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!selectedBranchId) return;
    const activeB = branches.find((b) => b.id === selectedBranchId);
    if (activeB) {
      setBranchNameEdit(activeB.name);
      setBranchCapEdit(String(activeB.max_capacity));
      setBranchAutoCheckoutEdit(String(activeB.auto_checkout_minutes));
    }
    const fetchBranchDetails = async () => {
      try {
        const overviewQuery =
          period === "custom"
            ? `period=custom&start_date=${customStart}&end_date=${customEnd}&branch_id=${selectedBranchId}`
            : `period=${period}&branch_id=${selectedBranchId}`;
        const [occ, slotData, kpi, retData, ovData] = await Promise.all([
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
          apiFetch<BusinessPeriodOverview>(
            `/analytics/business-overview/?${overviewQuery}`
          ).catch(() => null),
        ]);
        setOccupancy(occ);
        setSlots(Array.isArray(slotData) ? slotData : slotData.results || []);
        setKpiData(kpi);
        setInactiveMembers(retData?.members || []);
        setOverviewData(ovData);
      } catch (err) {
        setFeedback({
          type: "err",
          msg: err instanceof ApiError ? err.message : "Şube detayları alınamadı.",
        });
      }
    };
    fetchBranchDetails();
  }, [selectedBranchId, date, period, customStart, customEnd, branches]);

  useEffect(() => {
    if (activeTab !== "reports" || !tenantId) return;
    apiFetch<{ title: string; headers: string[]; rows: (string | number)[][] }>(
      `/billing/reports/export/?report_type=${reportType}&output=json`
    )
      .then((res) => setReportTable(res))
      .catch(() => setReportTable(null));
  }, [activeTab, reportType, tenantId]);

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

  const handleInspectLedger = async (memberId: string) => {
    setPayMemberId(memberId);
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
      await handleInspectLedger(payMemberId);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Üyelik başlatılamadı.",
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
      await handleInspectLedger(payMemberId);
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Tahsilat kaydedilemedi.",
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
      setFeedback({ type: "ok", msg: `E-Cüzdana ${formatTRY(topupAmount)} yüklendi.` });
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
        msg: `POS Satışı tamamlandı: ${res.product_name} (${formatTRY(res.total_amount)})`,
      });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? `${err.code}: ${err.message}` : "POS satışı başarısız.",
      });
    }
  };

  const handleSaveBranchSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBranchId) return;
    setFeedback(null);
    try {
      await apiFetch(`/branches/${selectedBranchId}/`, {
        method: "PATCH",
        body: JSON.stringify({
          name: branchNameEdit.trim(),
          max_capacity: Number(branchCapEdit) || 60,
          auto_checkout_minutes: Number(branchAutoCheckoutEdit) || 120,
        }),
      });
      setFeedback({ type: "ok", msg: "Şube ayarları güncellendi." });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Ayarlar kaydedilemedi.",
      });
    }
  };

  const handleExportMembersCsv = () => {
    const header = "Ad,Soyad,Telefon,E-posta\n";
    const rows = members
      .map((m) => `${m.first_name},${m.last_name},${m.phone},${m.email || ""}`)
      .join("\n");
    const blob = new Blob(["\uFEFF" + header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gympilot-uyeler-${date}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportBalanceReportCsv = () => {
    if (!balanceReport) return;
    const header = "Üye,Telefon,Toplam Borç,Toplam Tahsilat,Net Borç,Son Hareket\n";
    const rows = balanceReport.members
      .map(
        (r) =>
          `${r.full_name},${r.phone},${r.total_debit},${r.total_credit},${r.net_balance},${
            r.last_transaction_at ? new Date(r.last_transaction_at).toLocaleString("tr-TR") : "-"
          }`
      )
      .join("\n");
    const blob = new Blob(["\uFEFF" + header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gympilot-cari-bakiye-${date}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadExcelReport = async () => {
    const { token, tenantId: activeTenantId } = getStoredAuth();
    if (!token || !activeTenantId) return;
    try {
      const res = await fetch(
        `${API_BASE_URL}/billing/reports/export/?report_type=${reportType}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
            "X-Tenant-ID": activeTenantId,
          },
        }
      );
      if (!res.ok) throw new Error("Excel indirilemedi");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `gympilot-${reportType}-${date}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setFeedback({ type: "err", msg: "Excel (.xlsx) raporu indirilemedi." });
    }
  };

  const handleExportSelectedLedgerCsv = () => {
    if (!selectedLedger) return;
    const header = "Tarih Saat,Açıklama,Yön,Tutar\n";
    const rows = selectedLedger.entries
      .map(
        (ent) =>
          `${new Date(ent.created_at).toLocaleString("tr-TR")},${ent.description},${
            ent.direction === "debit" ? "Borç" : "Tahsilat"
          },${ent.amount}`
      )
      .join("\n");
    const blob = new Blob(["\uFEFF" + header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gympilot-cari-ekstre-${date}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDownloadTemplateCsv = () => {
    const template = "Ad;Soyad;Telefon;E-posta\nÖrnek;Üye;+905559990001;ornek@salon.com\n";
    const blob = new Blob(["\uFEFF" + template], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "gympilot-uye-sablon.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportMembers = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;
    setFeedback(null);
    try {
      const formData = new FormData();
      formData.append("file", importFile);
      const res = await apiFetch<{
        created_count: number;
        skipped_duplicates: number;
        errors: string[];
      }>("/members/import/", {
        method: "POST",
        body: formData,
      });
      setImportFile(null);
      setFeedback({
        type: "ok",
        msg: `Toplu yükleme tamamlandı: ${res.created_count} üye eklendi, ${res.skipped_duplicates} mükerrer kayıt atlandı.`,
      });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        msg: err instanceof ApiError ? err.message : "Dosya yüklenemedi.",
      });
    }
  };

  const activeTenant = me?.tenants.find((t) => t.tenant_id === tenantId);

  const normalizedQuery = memberSearch.trim().toLowerCase();
  const filteredMembers = normalizedQuery
    ? members.filter((m) =>
        `${m.first_name} ${m.last_name} ${m.phone} ${m.email || ""}`
          .toLowerCase()
          .includes(normalizedQuery)
      )
    : members;

  const sidebarItems: { id: BusinessTab; label: string; badge?: string | number }[] = [
    { id: "dashboard", label: "Dashboard & Doluluk" },
    { id: "members", label: "Üye İşlemleri", badge: members.length },
    { id: "billing", label: "Cari & Tahsilat" },
    { id: "slots", label: "Rezervasyon & Slotlar", badge: slots.length },
    { id: "pos", label: "Mini POS & E-Cüzdan", badge: products.length },
    { id: "retention", label: "Kayıp Önleme Radarı", badge: inactiveMembers.length },
    { id: "reports", label: "Raporlar & Denetim" },
    { id: "settings", label: "Ayarlar" },
  ];

  return (
    <div className="min-h-screen bg-[#060913] pb-16 text-slate-100 md:pb-0">
      <Navbar tenantName={activeTenant?.tenant_name} role={activeTenant?.role} />
      <main className="mx-auto max-w-7xl px-4 py-6">
        {!mounted ? (
          <div className="p-6 text-center text-sm text-slate-400">Yükleniyor...</div>
        ) : !tenantId ? (
          <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-6 text-center">
            <p className="text-slate-300">İşletme panelini görüntülemek için oturum açın.</p>
            <Link
              href="/login"
              className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950"
            >
              Giriş Yap
            </Link>
          </div>
        ) : (
          <div className="flex flex-col gap-6 lg:flex-row">
            {/* Left Sidebar (Desktop) & Horizontal Pills (Mobile) */}
            <aside className="w-full shrink-0 lg:w-64">
              <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-3">
                <div className="mb-2 hidden px-3 pt-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500 lg:block">
                  İşletme Menüsü
                </div>
                <nav className="flex gap-1.5 overflow-x-auto lg:flex-col">
                  {sidebarItems.map((item) => {
                    const active = activeTab === item.id;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => setActiveTab(item.id)}
                        className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-left text-xs font-semibold transition ${
                          active
                            ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                            : "text-slate-300 hover:bg-[#141C2F] hover:text-white border border-transparent"
                        }`}
                      >
                        <span>{item.label}</span>
                        {item.badge !== undefined && (
                          <span
                            className={`rounded-md px-1.5 py-0.5 text-[10px] font-mono-tabular ${
                              active
                                ? "bg-emerald-500/20 text-emerald-200"
                                : "bg-slate-800 text-slate-400"
                            }`}
                          >
                            {item.badge}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </nav>
              </div>
            </aside>

            {/* Right Main Content */}
            <div className="min-w-0 flex-1 space-y-6">
              {/* Top Filter Bar */}
              <div className="no-print flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0D1322] px-5 py-4">
                <div>
                  <h1 className="font-display text-xl font-bold text-white">
                    {sidebarItems.find((i) => i.id === activeTab)?.label}
                  </h1>
                  <p className="text-xs text-slate-400">
                    {activeTenant?.tenant_name || "GymPilot Business"} • Şube ve dönem filtreleri
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <select
                    value={selectedBranchId}
                    onChange={(e) => setSelectedBranchId(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs font-medium text-white"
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
                    className="rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs font-medium text-white"
                  />
                </div>
              </div>

              {feedback && (
                <div
                  className={`rounded-xl border p-3 text-sm ${
                    feedback.type === "ok"
                      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                      : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                  }`}
                >
                  {feedback.msg}
                </div>
              )}

              {/* TAB 1: DASHBOARD */}
              {activeTab === "dashboard" && (
                <div className="space-y-6">
                  {kpiData && (
                    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                      <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                        <div className="text-xs text-slate-400">Aktif Üyelik</div>
                        <div className="font-mono-tabular mt-1 text-2xl font-bold text-white">
                          {kpiData.kpis.active_memberships}
                        </div>
                        <div className="mt-1 text-xs text-amber-300">
                          7 günde bitecek: {kpiData.kpis.expiring_in_7_days}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                        <div className="text-xs text-slate-400">Bugünkü Giriş</div>
                        <div className="font-mono-tabular mt-1 text-2xl font-bold text-white">
                          {kpiData.kpis.today_checkins}
                        </div>
                        <div className="mt-1 text-xs text-slate-400">
                          Rezervasyon: {kpiData.kpis.today_confirmed_bookings}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                        <div className="text-xs text-slate-400">Günlük Tahsilat</div>
                        <div className="font-mono-tabular mt-1 text-2xl font-bold text-emerald-400">
                          {formatTRY(kpiData.kpis.today_revenue_collected)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-slate-800 bg-[#0D1322] p-4">
                        <div className="text-xs text-slate-400">Açık Bakım Bileti</div>
                        <div className="font-mono-tabular mt-1 text-2xl font-bold text-white">
                          {kpiData.kpis.open_maintenance_tickets}
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                    <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                      <div className="flex items-center justify-between">
                        <h2 className="text-base font-semibold text-white">Anlık Salon Doluluğu</h2>
                        {occupancy?.is_estimated && (
                          <span className="rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-300">
                            Tahmini (Auto-checkout: {occupancy.auto_checkout_count})
                          </span>
                        )}
                      </div>
                      <div className="mt-4 flex items-baseline gap-2">
                        <span className="font-mono-tabular text-4xl font-bold text-emerald-400">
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

                    <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                      <h2 className="text-base font-semibold text-white">Hızlı QR Check-in</h2>
                      <form onSubmit={handleQrCheckIn} className="mt-4 flex gap-2">
                        <input
                          type="text"
                          value={qrInput}
                          onChange={(e) => setQrInput(e.target.value)}
                          placeholder="Tek kullanımlık QR token yapıştırın..."
                          className="flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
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

                  {/* Period Filter + Visual Charts */}
                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <h2 className="text-base font-semibold text-white">
                          Dönemsel Performans & Grafikler
                        </h2>
                        {overviewData && (
                          <p className="text-xs text-slate-400">
                            {overviewData.start_date} – {overviewData.end_date} • Toplam Giriş:{" "}
                            <strong className="text-white">{overviewData.summary.total_checkins}</strong>{" "}
                            • Tahsilat:{" "}
                            <strong className="text-emerald-400">
                              {formatTRY(overviewData.summary.total_revenue)}
                            </strong>
                          </p>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 text-xs">
                        {(
                          [
                            ["today", "Bugün"],
                            ["week", "Bu Hafta"],
                            ["month", "Bu Ay"],
                            ["custom", "Özel Tarih"],
                          ] as const
                        ).map(([key, label]) => (
                          <button
                            key={key}
                            type="button"
                            onClick={() => setPeriod(key)}
                            className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                              period === key
                                ? "bg-emerald-500 text-slate-950"
                                : "border border-slate-700 bg-[#060913] text-slate-300 hover:border-slate-500"
                            }`}
                          >
                            {label}
                          </button>
                        ))}
                      </div>
                    </div>

                    {period === "custom" && (
                      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                        <span className="text-slate-400">Başlangıç:</span>
                        <input
                          type="date"
                          value={customStart}
                          onChange={(e) => setCustomStart(e.target.value)}
                          className="rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-1.5 text-white"
                        />
                        <span className="text-slate-400">Bitiş:</span>
                        <input
                          type="date"
                          value={customEnd}
                          onChange={(e) => setCustomEnd(e.target.value)}
                          className="rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-1.5 text-white"
                        />
                      </div>
                    )}

                    {overviewData && (
                      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
                        {/* Chart 1: Daily Revenue & Checkins */}
                        <div className="rounded-xl border border-slate-800 bg-[#060913] p-4">
                          <div className="text-xs font-semibold text-slate-300">
                            Günlük Tahsilat Trendi (TL)
                          </div>
                          {(() => {
                            const maxRev = Math.max(
                              1,
                              ...overviewData.daily_series.map((d) => d.revenue)
                            );
                            return (
                              <div className="mt-4 flex h-36 items-end gap-1.5">
                                {overviewData.daily_series.map((d) => {
                                  const pct = Math.max(4, Math.round((d.revenue / maxRev) * 100));
                                  return (
                                    <div
                                      key={d.date}
                                      title={`${d.date}: ${formatTRY(d.revenue)} (${d.checkins} giriş)`}
                                      className="group flex flex-1 flex-col items-center justify-end h-full"
                                    >
                                      <div
                                        style={{ height: `${pct}%` }}
                                        className="w-full min-w-[6px] rounded-t bg-emerald-500/80 transition group-hover:bg-emerald-400"
                                      />
                                      <span className="mt-1.5 text-[9px] text-slate-500">
                                        {d.date.slice(8)}
                                      </span>
                                    </div>
                                  );
                                })}
                              </div>
                            );
                          })()}
                        </div>

                        {/* Chart 2: Hourly Check-in Distribution */}
                        <div className="rounded-xl border border-slate-800 bg-[#060913] p-4">
                          <div className="text-xs font-semibold text-slate-300">
                            Saatlik Giriş Yoğunluğu (07:00 – 22:00)
                          </div>
                          {(() => {
                            const maxH = Math.max(
                              1,
                              ...overviewData.hourly_checkins.map((h) => h.count)
                            );
                            return (
                              <div className="mt-4 flex h-36 items-end gap-1">
                                {overviewData.hourly_checkins.map((h) => {
                                  const pct =
                                    h.count === 0 ? 4 : Math.max(10, Math.round((h.count / maxH) * 100));
                                  return (
                                    <div
                                      key={h.hour}
                                      title={`${h.hour}: ${h.count} giriş`}
                                      className="group flex flex-1 flex-col items-center justify-end h-full"
                                    >
                                      <div
                                        style={{ height: `${pct}%` }}
                                        className={`w-full rounded-t transition ${
                                          h.count > 0
                                            ? "bg-amber-400/85 group-hover:bg-amber-300"
                                            : "bg-slate-800"
                                        }`}
                                      />
                                      <span className="mt-1.5 text-[9px] text-slate-500">
                                        {h.hour.slice(0, 2)}
                                      </span>
                                    </div>
                                  );
                                })}
                              </div>
                            );
                          })()}
                        </div>
                      </div>
                    )}
                  </section>
                </div>
              )}

              {/* TAB 2: MEMBERS */}
              {activeTab === "members" && (
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                  <div className="space-y-6 lg:col-span-5">
                    <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                      <h2 className="text-base font-semibold text-white">Yeni Üye Kaydı</h2>
                      <form onSubmit={handleCreateMember} className="mt-4 space-y-3">
                        <input
                          type="text"
                          required
                          value={firstName}
                          onChange={(e) => setFirstName(e.target.value)}
                          placeholder="Ad"
                          className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                        />
                        <input
                          type="text"
                          required
                          value={lastName}
                          onChange={(e) => setLastName(e.target.value)}
                          placeholder="Soyad"
                          className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                        />
                        <input
                          type="text"
                          required
                          value={phone}
                          onChange={(e) => setPhone(e.target.value)}
                          placeholder="Telefon (+90555...)"
                          className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                        />
                        <button
                          type="submit"
                          className="w-full rounded-lg bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                        >
                          Üye Kaydını Oluştur
                        </button>
                      </form>
                    </section>

                    <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                      <div className="flex items-center justify-between gap-2">
                        <h2 className="text-base font-semibold text-white">
                          Excel / CSV Toplu Üye Yükle
                        </h2>
                        <button
                          type="button"
                          onClick={handleDownloadTemplateCsv}
                          className="text-xs font-semibold text-emerald-400 hover:text-emerald-300"
                        >
                          Şablon İndir
                        </button>
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        Sütunlar: <code className="text-slate-300">Ad, Soyad, Telefon, E-posta</code>{" "}
                        (.xlsx veya .csv)
                      </p>
                      <form onSubmit={handleImportMembers} className="mt-4 space-y-3">
                        <input
                          type="file"
                          accept=".xlsx,.csv"
                          onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                          className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs text-slate-300 file:mr-3 file:rounded-md file:border-0 file:bg-emerald-500/20 file:px-3 file:py-1 file:text-xs file:font-semibold file:text-emerald-300"
                        />
                        <button
                          type="submit"
                          disabled={!importFile}
                          className="w-full rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-4 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25 disabled:opacity-40"
                        >
                          Listeyi Yükle
                        </button>
                      </form>
                    </section>
                  </div>

                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6 lg:col-span-7">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h2 className="text-base font-semibold text-white">
                        Kayıtlı Üyeler ({filteredMembers.length} / {members.length})
                      </h2>
                      <input
                        type="search"
                        value={memberSearch}
                        onChange={(e) => setMemberSearch(e.target.value)}
                        placeholder="Ad, soyad veya telefon ara..."
                        className="w-full sm:w-64 rounded-lg border border-slate-700 bg-[#060913] px-3 py-1.5 text-xs text-white focus:border-emerald-500 focus:outline-none"
                      />
                    </div>
                    <div className="mt-4 max-h-96 space-y-2 overflow-y-auto pr-1">
                      {filteredMembers.length === 0 ? (
                        <p className="py-4 text-center text-xs text-slate-400">
                          Aramayla eşleşen üye bulunamadı.
                        </p>
                      ) : (
                        filteredMembers.map((m) => (
                          <button
                            key={m.id}
                            type="button"
                            onClick={() => {
                              handleInspectLedger(m.id);
                              setActiveTab("billing");
                            }}
                            className="flex w-full items-center justify-between rounded-xl border border-slate-800 bg-[#060913] px-4 py-3 text-left text-xs transition hover:border-emerald-500/40"
                          >
                            <div>
                              <div className="text-sm font-semibold text-white">
                                {m.first_name} {m.last_name}
                              </div>
                              <div className="text-slate-400">{m.email || "E-posta yok"}</div>
                            </div>
                            <div className="text-right">
                              <div className="font-mono-tabular text-slate-200">{m.phone}</div>
                              <div className="text-[11px] text-emerald-400">Cari Gör →</div>
                            </div>
                          </button>
                        ))
                      )}
                    </div>
                  </section>
                </div>
              )}

              {/* TAB 3: BILLING */}
              {activeTab === "billing" && (
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                  <section className="no-print rounded-2xl border border-slate-800 bg-[#0D1322] p-6 lg:col-span-5">
                    <h2 className="text-base font-semibold text-white">
                      Paket Başlat & Tahsilat Al
                    </h2>
                    <div className="mt-4 space-y-3">
                      <input
                        type="search"
                        value={memberSearch}
                        onChange={(e) => {
                          const q = e.target.value;
                          setMemberSearch(q);
                          const norm = q.trim().toLowerCase();
                          const firstMatch = norm
                            ? members.find((m) =>
                                `${m.first_name} ${m.last_name} ${m.phone} ${m.email || ""}`
                                  .toLowerCase()
                                  .includes(norm)
                              )
                            : members[0];
                          if (firstMatch) handleInspectLedger(firstMatch.id);
                        }}
                        placeholder="Üye ara (ad, soyad veya telefon)..."
                        className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs text-white focus:border-emerald-500 focus:outline-none"
                      />
                      <select
                        value={payMemberId}
                        onChange={(e) => handleInspectLedger(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                      >
                        {filteredMembers.length === 0 ? (
                          <option value="">Eşleşen üye yok</option>
                        ) : (
                          filteredMembers.map((m) => (
                            <option key={m.id} value={m.id}>
                              {m.first_name} {m.last_name} ({m.phone})
                            </option>
                          ))
                        )}
                      </select>

                      <div className="flex flex-wrap gap-2">
                        <select
                          value={payPlanId}
                          onChange={(e) => setPayPlanId(e.target.value)}
                          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-xs text-white"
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
                          className="shrink-0 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/20"
                        >
                          Paket Başlat
                        </button>
                      </div>

                      <form onSubmit={handleRecordPayment} className="flex flex-wrap gap-2">
                        <input
                          type="number"
                          step="0.01"
                          value={payAmount}
                          onChange={(e) => setPayAmount(e.target.value)}
                          placeholder="Tahsilat (TL)"
                          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-sm text-white"
                        />
                        <select
                          value={payMethod}
                          onChange={(e) => setPayMethod(e.target.value)}
                          className="shrink-0 rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-2 text-xs text-white"
                        >
                          <option value="pos">POS</option>
                          <option value="cash">Nakit</option>
                          <option value="bank_transfer">Havale</option>
                        </select>
                        <button
                          type="submit"
                          className="shrink-0 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
                        >
                          Tahsilat Al
                        </button>
                      </form>
                    </div>
                  </section>

                  <section className="print-card rounded-2xl border border-slate-800 bg-[#0D1322] p-6 lg:col-span-7">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h2 className="text-base font-semibold text-white">Cari Hesap Defteri</h2>
                      <div className="flex items-center gap-2">
                        {selectedLedger && (
                          <>
                            <span className="font-mono-tabular text-sm font-bold text-emerald-400">
                              Net Borç: {formatTRY(selectedLedger.net_balance)}
                            </span>
                            <button
                              type="button"
                              onClick={handleExportSelectedLedgerCsv}
                              className="no-print rounded-md border border-slate-700 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-emerald-500/50"
                            >
                              CSV
                            </button>
                            <button
                              type="button"
                              onClick={() => window.print()}
                              className="no-print rounded-md border border-slate-700 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-emerald-500/50"
                            >
                              Yazdır
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                    {!selectedLedger ? (
                      <p className="mt-4 text-sm text-slate-400">
                        Cari hareketleri görmek için sol taraftan bir üye seçin.
                      </p>
                    ) : (
                      <div className="mt-4 max-h-80 space-y-2 overflow-y-auto text-xs">
                        {selectedLedger.entries.map((ent) => (
                          <div
                            key={ent.id}
                            className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-[#060913] px-3 py-2.5"
                          >
                            <div>
                              <div className="text-slate-200">{ent.description}</div>
                              <div className="font-mono-tabular mt-0.5 text-[10px] text-slate-500">
                                {new Date(ent.created_at).toLocaleString("tr-TR")}
                              </div>
                            </div>
                            <span
                              className={`font-mono-tabular shrink-0 font-semibold ${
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
                </div>
              )}

              {/* TAB 4: SLOTS */}
              {activeTab === "slots" && (
                <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <h2 className="text-base font-semibold text-white">
                      Zaman Dilimleri ve Rezervasyon Kontenjanı ({date})
                    </h2>
                    <form onSubmit={handleCreateSlot} className="flex items-center gap-2 text-xs">
                      <input
                        type="time"
                        value={slotStart}
                        onChange={(e) => setSlotStart(e.target.value)}
                        className="rounded-lg border border-slate-700 bg-[#060913] px-2 py-1.5 text-white"
                      />
                      <span>–</span>
                      <input
                        type="time"
                        value={slotEnd}
                        onChange={(e) => setSlotEnd(e.target.value)}
                        className="rounded-lg border border-slate-700 bg-[#060913] px-2 py-1.5 text-white"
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
                          className="rounded-xl border border-slate-800 bg-[#060913] p-4"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-mono-tabular font-semibold text-white">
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
              )}

              {/* TAB 5: MINI POS */}
              {activeTab === "pos" && (
                <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                    <h2 className="text-base font-semibold text-white">Mini POS Ürün Kataloğu</h2>
                    <form onSubmit={handleCreateProduct} className="mt-4 flex flex-wrap gap-2 text-xs">
                      <input
                        type="text"
                        value={prodName}
                        onChange={(e) => setProdName(e.target.value)}
                        placeholder="Ürün (ör: Protein Shake)"
                        className="flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                      />
                      <input
                        type="number"
                        step="0.01"
                        value={prodPrice}
                        onChange={(e) => setProdPrice(e.target.value)}
                        placeholder="Fiyat (TL)"
                        className="w-24 rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-2 text-white"
                      />
                      <input
                        type="number"
                        value={prodStock}
                        onChange={(e) => setProdStock(e.target.value)}
                        placeholder="Stok"
                        className="w-20 rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-2 text-white"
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
                            className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#060913] px-3 py-2"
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

                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                    <div className="flex items-center justify-between">
                      <h2 className="text-base font-semibold text-white">
                        Hızlı POS Satışı & E-Cüzdan
                      </h2>
                      {walletBalance !== null && (
                        <span className="font-mono-tabular text-xs font-semibold text-emerald-400">
                          Cüzdan: {formatTRY(walletBalance)}
                        </span>
                      )}
                    </div>
                    <div className="mt-4 space-y-3 text-xs">
                      <select
                        value={payMemberId}
                        onChange={(e) => setPayMemberId(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                      >
                        {members.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.first_name} {m.last_name} ({m.phone})
                          </option>
                        ))}
                      </select>

                      <div className="flex gap-2">
                        <input
                          type="number"
                          value={topupAmount}
                          onChange={(e) => setTopupAmount(e.target.value)}
                          className="w-28 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                        />
                        <button
                          type="button"
                          onClick={handleWalletTopup}
                          className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 font-semibold text-emerald-300 hover:bg-emerald-500/20"
                        >
                          Seçili Üye E-Cüzdana Yükle
                        </button>
                      </div>

                      <form onSubmit={handlePosSell} className="flex flex-wrap gap-2">
                        <select
                          value={posProductId}
                          onChange={(e) => setPosProductId(e.target.value)}
                          className="flex-1 rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                        >
                          {products.map((pr) => (
                            <option key={pr.id} value={pr.id}>
                              {pr.name} ({formatTRY(pr.price)})
                            </option>
                          ))}
                        </select>
                        <select
                          value={posSource}
                          onChange={(e) => setPosSource(e.target.value)}
                          className="rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-2 text-white"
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
                    </div>
                  </section>
                </div>
              )}

              {/* TAB 6: RETENTION */}
              {activeTab === "retention" && (
                <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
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
                          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#060913] px-4 py-3 text-xs"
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
              )}

              {/* TAB 7: REPORTS */}
              {activeTab === "reports" && (
                <div className="space-y-6">
                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <h2 className="text-base font-semibold text-white">
                          İşletme Raporları & Dışa Aktarım
                        </h2>
                        <p className="text-xs text-slate-400">
                          Metrik tanımları, veri kalitesi ve Excel uyumlu CSV aktarımı
                        </p>
                      </div>
                      <div className="no-print flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={handleDownloadExcelReport}
                          className="rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
                        >
                          Excel (.xlsx) İndir
                        </button>
                        <button
                          type="button"
                          onClick={handleExportBalanceReportCsv}
                          className="rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25"
                        >
                          CSV İndir
                        </button>
                        <button
                          type="button"
                          onClick={handleExportMembersCsv}
                          className="rounded-lg border border-slate-700 bg-[#060913] px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-slate-500"
                        >
                          Üye Listesi CSV
                        </button>
                        <button
                          type="button"
                          onClick={() => window.print()}
                          className="rounded-lg border border-slate-700 bg-[#060913] px-4 py-2 text-xs font-bold text-white hover:border-emerald-500"
                        >
                          PDF / Yazdır
                        </button>
                      </div>
                    </div>

                    {/* Report Type Selector Pills */}
                    <div className="no-print mt-4 flex flex-wrap gap-2 text-xs">
                      {(
                        [
                          ["balances", "Toplu Cari Bakiye"],
                          ["debtors", "Borçlular Dökümü"],
                          ["overdue", "Ödeme Tarihi Geçmişler"],
                          ["ledger_details", "Tüm Carilerin Ayrıntılı Dökümü"],
                        ] as const
                      ).map(([key, label]) => (
                        <button
                          key={key}
                          type="button"
                          onClick={() => {
                            setReportType(key);
                            setReportPage(1);
                          }}
                          className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                            reportType === key
                              ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                              : "border border-slate-800 bg-[#060913] text-slate-400 hover:text-white"
                          }`}
                        >
                          {label}
                        </button>
                      ))}
                    </div>

                    {balanceReport && (
                      <div className="print-card mt-6">
                        <div className="grid grid-cols-3 gap-3 text-xs">
                          <div className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                            <div className="text-slate-400">Toplam Borçlandırma</div>
                            <div className="font-mono-tabular mt-1 text-base font-bold text-white">
                              {formatTRY(balanceReport.grand_total_debit)}
                            </div>
                          </div>
                          <div className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                            <div className="text-slate-400">Toplam Tahsilat</div>
                            <div className="font-mono-tabular mt-1 text-base font-bold text-emerald-400">
                              {formatTRY(balanceReport.grand_total_credit)}
                            </div>
                          </div>
                          <div className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                            <div className="text-slate-400">Kalan Net Alacak</div>
                            <div className="font-mono-tabular mt-1 text-base font-bold text-amber-300">
                              {formatTRY(balanceReport.grand_net_balance)}
                            </div>
                          </div>
                        </div>

                        {reportTable && (() => {
                          const totalRows = reportTable.rows.length;
                          const totalPages = Math.max(1, Math.ceil(totalRows / reportPageSize));
                          const currentPage = Math.min(reportPage, totalPages);
                          const startIdx = (currentPage - 1) * reportPageSize;
                          const pagedRows = reportTable.rows.slice(
                            startIdx,
                            startIdx + reportPageSize
                          );
                          const numericCols = reportTable.headers.map((_, cIdx) =>
                            reportTable.rows.some((r) => typeof r[cIdx] === "number")
                          );
                          const sumCols = (rowsSubset: (string | number)[][]) =>
                            reportTable.headers.map((_, cIdx) =>
                              numericCols[cIdx]
                                ? rowsSubset.reduce(
                                    (acc, r) =>
                                      acc + (typeof r[cIdx] === "number" ? (r[cIdx] as number) : 0),
                                    0
                                  )
                                : null
                            );
                          const pageTotals = sumCols(pagedRows);
                          const grandTotals = sumCols(reportTable.rows);

                          return (
                            <div className="mt-5">
                              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                                <div className="text-sm font-bold text-white">
                                  {reportTable.title} ({totalRows} kayıt)
                                </div>
                                <div className="no-print flex items-center gap-2 text-xs text-slate-400">
                                  <label htmlFor="report-page-size">Sayfa başı:</label>
                                  <select
                                    id="report-page-size"
                                    value={reportPageSize}
                                    onChange={(e) => {
                                      setReportPageSize(Number(e.target.value));
                                      setReportPage(1);
                                    }}
                                    className="rounded-lg border border-slate-700 bg-[#060913] px-2.5 py-1 text-xs text-white outline-none focus:border-emerald-400"
                                  >
                                    {[10, 20, 50, 100].map((size) => (
                                      <option key={size} value={size}>
                                        {size}
                                      </option>
                                    ))}
                                  </select>
                                </div>
                              </div>
                              <div className="overflow-x-auto">
                                <table className="w-full text-left text-xs">
                                  <thead className="border-b border-slate-800 text-slate-400">
                                    <tr>
                                      {reportTable.headers.map((h) => (
                                        <th key={h} className="py-2 pr-3">
                                          {h}
                                        </th>
                                      ))}
                                    </tr>
                                  </thead>
                                  <tbody className="divide-y divide-slate-800/60">
                                    {totalRows === 0 ? (
                                      <tr>
                                        <td
                                          colSpan={reportTable.headers.length}
                                          className="py-4 text-center text-slate-400"
                                        >
                                          Bu rapor türü için kayıt bulunamadı.
                                        </td>
                                      </tr>
                                    ) : (
                                      pagedRows.map((row, rIdx) => (
                                        <tr key={startIdx + rIdx}>
                                          {row.map((cell, cIdx) => (
                                            <td key={cIdx} className="py-2 pr-3 text-slate-200">
                                              {typeof cell === "number" ? formatTRY(cell) : cell}
                                            </td>
                                          ))}
                                        </tr>
                                      ))
                                    )}
                                  </tbody>
                                  {totalRows > 0 && (
                                    <tfoot className="border-t-2 border-slate-700 bg-[#060913]/80">
                                      <tr>
                                        {reportTable.headers.map((_, cIdx) => (
                                          <td
                                            key={`page-${cIdx}`}
                                            className="py-2 pr-3 font-semibold text-emerald-300"
                                          >
                                            {cIdx === 0
                                              ? `Sayfa Alt Toplamı (${pagedRows.length} kayıt)`
                                              : pageTotals[cIdx] !== null
                                                ? formatTRY(pageTotals[cIdx] as number)
                                                : ""}
                                          </td>
                                        ))}
                                      </tr>
                                      {totalPages > 1 && (
                                        <tr className="border-t border-slate-800/80">
                                          {reportTable.headers.map((_, cIdx) => (
                                            <td
                                              key={`grand-${cIdx}`}
                                              className="py-2 pr-3 font-bold text-white"
                                            >
                                              {cIdx === 0
                                                ? `Genel Toplam (${totalRows} kayıt)`
                                                : grandTotals[cIdx] !== null
                                                  ? formatTRY(grandTotals[cIdx] as number)
                                                  : ""}
                                            </td>
                                          ))}
                                        </tr>
                                      )}
                                    </tfoot>
                                  )}
                                </table>
                              </div>
                              {totalRows > 0 && (
                                <div className="no-print mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                                  <div>
                                    Gösterilen: {startIdx + 1}–
                                    {Math.min(startIdx + reportPageSize, totalRows)} / {totalRows}{" "}
                                    kayıt
                                  </div>
                                  <div className="flex items-center gap-2">
                                    <button
                                      type="button"
                                      disabled={currentPage <= 1}
                                      onClick={() => setReportPage((p) => Math.max(1, p - 1))}
                                      className="rounded-lg border border-slate-700 bg-[#060913] px-3 py-1 font-semibold text-slate-200 transition hover:border-emerald-400 disabled:cursor-not-allowed disabled:opacity-40"
                                    >
                                      Önceki
                                    </button>
                                    <span className="font-mono-tabular text-slate-300">
                                      Sayfa {currentPage} / {totalPages}
                                    </span>
                                    <button
                                      type="button"
                                      disabled={currentPage >= totalPages}
                                      onClick={() =>
                                        setReportPage((p) => Math.min(totalPages, p + 1))
                                      }
                                      className="rounded-lg border border-slate-700 bg-[#060913] px-3 py-1 font-semibold text-slate-200 transition hover:border-emerald-400 disabled:cursor-not-allowed disabled:opacity-40"
                                    >
                                      Sonraki
                                    </button>
                                  </div>
                                </div>
                              )}
                            </div>
                          );
                        })()}
                      </div>
                    )}

                    {kpiData?.definitions && (
                      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
                        {Object.entries(kpiData.definitions).map(([key, desc]) => (
                          <div key={key} className="rounded-xl border border-slate-800 bg-[#060913] p-3">
                            <div className="font-semibold text-emerald-300">{key}</div>
                            <div className="mt-1 text-slate-400">{desc}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                    <h2 className="text-base font-semibold text-white">
                      Güvenlik & İşlem Denetim Kayıtları (Audit Log)
                    </h2>
                    {auditLogs.length === 0 ? (
                      <p className="mt-3 text-sm text-slate-400">Henüz denetim kaydı yok.</p>
                    ) : (
                      <div className="mt-4 max-h-72 space-y-2 overflow-y-auto text-xs">
                        {auditLogs.map((log) => (
                          <div
                            key={log.id}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#060913] px-3 py-2"
                          >
                            <div>
                              <span className="font-mono-tabular font-semibold text-emerald-300">
                                {log.action}
                              </span>{" "}
                              <span className="text-slate-400">• {log.target_type}</span>
                            </div>
                            <div className="text-slate-400">
                              {log.actor_username || "sistem"} •{" "}
                              {new Date(log.created_at).toLocaleString("tr-TR")}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>
                </div>
              )}

              {/* TAB 8: SETTINGS */}
              {activeTab === "settings" && (
                <section className="max-w-xl rounded-2xl border border-slate-800 bg-[#0D1322] p-6">
                  <h2 className="text-base font-semibold text-white">Şube & Kapasite Ayarları</h2>
                  <p className="mt-1 text-xs text-slate-400">
                    Seçili şubenin fiziksel kapasitesini ve otomatik çıkış (TTL) süresini güncelleyin.
                  </p>
                  <form onSubmit={handleSaveBranchSettings} className="mt-5 space-y-4 text-sm">
                    <div>
                      <label className="block text-xs font-medium text-slate-300">Şube Adı</label>
                      <input
                        type="text"
                        required
                        value={branchNameEdit}
                        onChange={(e) => setBranchNameEdit(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-medium text-slate-300">
                          Maksimum Kapasite
                        </label>
                        <input
                          type="number"
                          min={1}
                          required
                          value={branchCapEdit}
                          onChange={(e) => setBranchCapEdit(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-300">
                          Auto-Checkout (Dakika)
                        </label>
                        <input
                          type="number"
                          min={15}
                          required
                          value={branchAutoCheckoutEdit}
                          onChange={(e) => setBranchAutoCheckoutEdit(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-slate-700 bg-[#060913] px-3 py-2 text-white"
                        />
                      </div>
                    </div>
                    <button
                      type="submit"
                      className="rounded-lg bg-emerald-500 px-5 py-2.5 text-xs font-bold text-slate-950 hover:bg-emerald-400"
                    >
                      Ayarları Kaydet
                    </button>
                  </form>
                </section>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
