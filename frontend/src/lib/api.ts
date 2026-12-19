export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface ApiErrorPayload {
  code?: string;
  message?: string;
  details?: unknown;
}

export class ApiError extends Error {
  status: number;
  code: string;
  details?: unknown;

  constructor(status: number, payload: ApiErrorPayload) {
    super(payload.message || "İstek başarısız oldu.");
    this.status = status;
    this.code = payload.code || "ERROR";
    this.details = payload.details;
  }
}

export interface TenantRole {
  tenant_id: string;
  tenant_name: string;
  tenant_slug: string;
  role: string;
  branch_ids: string[];
}

export interface AuthMeResponse {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  is_superuser: boolean;
  tenants: TenantRole[];
}

export interface Branch {
  id: string;
  tenant_id: string;
  name: string;
  max_capacity: number;
  auto_checkout_minutes: number;
  is_active: boolean;
}

export interface TimeSlot {
  id: string;
  branch: string;
  slot_date: string;
  start_time: string;
  end_time: string;
  max_capacity: number;
  walkin_reserved: number;
  reserved_count: number;
  available_spots: number;
  density_label: string;
}

export interface OccupancyStatus {
  branch_id: string;
  max_capacity: number;
  current_inside: number;
  auto_checkout_count: number;
  is_estimated: boolean;
}

export interface QrTokenResponse {
  qr_token: string;
  expires_in_seconds: number;
  member_id: string;
}

export interface Exercise {
  id: string;
  name: string;
  muscle_group: string;
  equipment: string;
  difficulty: string;
  safety_notes: string;
}

export interface WorkoutProgramItem {
  id: string;
  exercise_id: string;
  exercise_name: string;
  day_of_week: number;
  sets: number;
  reps: string;
  rest_seconds: number;
  order: number;
}

export interface WorkoutProgram {
  id: string;
  member: string;
  title: string;
  version: number;
  start_date: string;
  end_date: string | null;
  is_active: boolean;
  items: WorkoutProgramItem[];
}

export interface ProgressMeasurement {
  id: string;
  member: string;
  measured_date: string;
  weight_kg: string;
  body_fat_pct: string | null;
  notes: string;
  is_private: boolean;
}

export interface GroupClassSession {
  id: string;
  branch: string;
  instructor: string;
  title: string;
  class_date: string;
  start_time: string;
  end_time: string;
  max_capacity: number;
  enrolled_count: number;
}

export interface BusinessKpiResponse {
  date: string;
  branch_id: string | null;
  generated_at: string;
  kpis: {
    active_memberships: number;
    expiring_in_7_days: number;
    today_checkins: number;
    current_inside: number;
    current_inside_is_estimated: boolean;
    today_confirmed_bookings: number;
    today_revenue_collected: string;
    open_maintenance_tickets: number;
  };
  definitions?: Record<string, string>;
}

export interface AuditLogRecord {
  id: string;
  action: string;
  target_type: string;
  target_id: string;
  actor_username: string | null;
  created_at: string;
}

export interface BusinessPeriodOverview {
  period: string;
  start_date: string;
  end_date: string;
  summary: {
    total_checkins: number;
    total_bookings: number;
    total_revenue: string;
  };
  daily_series: {
    date: string;
    checkins: number;
    revenue: number;
    bookings: number;
  }[];
  hourly_checkins: {
    hour: string;
    count: number;
  }[];
}

export interface BillingBalanceReport {
  grand_total_debit: string;
  grand_total_credit: string;
  grand_net_balance: string;
  members: {
    member_id: string;
    full_name: string;
    phone: string;
    total_debit: string;
    total_credit: string;
    net_balance: string;
    last_transaction_at: string | null;
  }[];
}

export interface AiCoachResponse {
  blocked: boolean;
  answer: string;
  sources: string[];
}

export interface DietMeal {
  slot: string;
  name: string;
  target_calories: number;
  youtube_query?: string;
  youtube_url?: string;
}

export interface DietPlan {
  id: string;
  title: string;
  daily_calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  water_liters: string;
  meals: DietMeal[];
  disclaimer: string;
  is_active: boolean;
}

export interface MealSuggestionResponse {
  meal_slot: string;
  date: string;
  is_training_day: boolean;
  context_note: string;
  target_calories: number;
  suggestions: {
    name: string;
    estimated_calories: number;
    youtube_query?: string;
    youtube_url?: string;
  }[];
  disclaimer: string;
}

export interface MemberRecord {
  id: string;
  first_name: string;
  last_name: string;
  phone: string;
  email: string;
  is_active: boolean;
}

export interface MembershipPlanRecord {
  id: string;
  name: string;
  duration_days: number;
  price: string;
  currency: string;
}

export interface MemberLedgerResponse {
  member_id: string;
  net_balance: string;
  entries: {
    id: string;
    entry_type: string;
    direction: string;
    amount: string;
    description: string;
    created_at: string;
  }[];
}

export interface TrainerProfileRecord {
  id: string;
  user: number;
  username: string;
  specialties: string;
  is_active: boolean;
}

export interface InactiveMemberItem {
  member_id: string;
  full_name: string;
  phone: string;
  membership_end_date: string;
  last_checkin_at: string | null;
  days_since_last_visit: number;
}

export interface ProductRecord {
  id: string;
  name: string;
  category: string;
  price: string;
  stock_quantity: number;
  is_active: boolean;
}

export function formatTRY(value: string | number): string {
  const num = typeof value === "string" ? Number(value) : value;
  if (Number.isNaN(num)) return `${value} TL`;
  return `${new Intl.NumberFormat("tr-TR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num)} TL`;
}

export interface ProfileData {
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  specialties: string;
  bio: string;
  has_member_profile: boolean;
  has_trainer_profile: boolean;
}

export interface ProgressPhotoRecord {
  id: string;
  image_url: string;
  caption: string;
  taken_at: string;
  is_private: boolean;
}

export interface MyLedgerResponse extends MemberLedgerResponse {
  wallet_balance: string;
}

export function getPortalForRole(role: string | null): "/business" | "/coach" | "/member" {
  if (role === "member") return "/member";
  if (role === "trainer" || role === "group_instructor") return "/coach";
  return "/business";
}

export function getStoredAuth(): {
  token: string | null;
  tenantId: string | null;
  role: string | null;
} {
  if (typeof window === "undefined") return { token: null, tenantId: null, role: null };
  return {
    token: localStorage.getItem("gp_access_token"),
    tenantId: localStorage.getItem("gp_tenant_id"),
    role: localStorage.getItem("gp_active_role"),
  };
}

export function setStoredAuth(token: string, tenantId?: string, role?: string) {
  localStorage.setItem("gp_access_token", token);
  if (tenantId) localStorage.setItem("gp_tenant_id", tenantId);
  if (role) localStorage.setItem("gp_active_role", role);
}

export function clearStoredAuth() {
  localStorage.removeItem("gp_access_token");
  localStorage.removeItem("gp_tenant_id");
  localStorage.removeItem("gp_active_role");
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit & { tenantId?: string | null; idempotencyKey?: string } = {}
): Promise<T> {
  const { token, tenantId: storedTenant } = getStoredAuth();
  const activeTenant = options.tenantId !== undefined ? options.tenantId : storedTenant;

  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (activeTenant) {
    headers.set("X-Tenant-ID", activeTenant);
  }
  if (options.idempotencyKey) {
    headers.set("Idempotency-Key", options.idempotencyKey);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let payload: ApiErrorPayload = {};
    try {
      payload = await res.json();
    } catch {
      payload = { message: res.statusText };
    }
    throw new ApiError(res.status, payload);
  }

  return res.json() as Promise<T>;
}
