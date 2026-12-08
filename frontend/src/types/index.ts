export type UserRole = 'ADMIN' | 'TENANT';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  tenant_id?: number | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export type PropertyType = 'apartment' | 'house' | 'commercial' | 'studio';
export type PropertyStatus = 'AVAILABLE' | 'OCCUPIED' | 'MAINTENANCE';

export interface Property {
  id: number;
  title: string;
  address: string;
  city: string;
  state: string;
  postal_code: string;
  property_type: PropertyType;
  bedrooms: number;
  bathrooms: number;
  area_sqft: number;
  monthly_rent: number;
  security_deposit: number;
  status: PropertyStatus;
  description?: string | null;
  created_at: string;
}

export interface PropertyDetail extends Property {
  active_lease?: {
    id: number;
    tenant_id: number;
    tenant_name: string;
    tenant_email: string;
    start_date: string;
    end_date: string;
    monthly_rent: number;
    due_day_of_month: number;
    status: string;
  } | null;
  payment_history: Array<{
    id: number;
    lease_id: number;
    amount_due: number;
    amount_paid: number;
    due_date: string;
    paid_date?: string | null;
    status: string;
    method?: string | null;
  }>;
}

export interface Tenant {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  id_proof_number: string;
  emergency_contact?: string | null;
  notes?: string | null;
  user_id?: number | null;
  created_at: string;
}

export interface RiskScore {
  tenant_id: number;
  tenant_name: string;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  score: number;
  total_payments: number;
  late_or_overdue_count: number;
  partial_count: number;
  on_time_rate: number;
  explanation: string;
  ai_generated: boolean;
}

export interface Lease {
  id: number;
  property_id: number;
  tenant_id: number;
  start_date: string;
  end_date: string;
  monthly_rent: number;
  due_day_of_month: number;
  deposit_paid: number;
  status: 'ACTIVE' | 'ENDED' | 'TERMINATED';
  created_at: string;
  property_title?: string | null;
  tenant_name?: string | null;
  tenant_email?: string | null;
}

export type PaymentMethod = 'CASH' | 'UPI' | 'BANK_TRANSFER' | 'CARD' | 'CHEQUE';
export type PaymentStatus = 'PENDING' | 'PAID' | 'PARTIAL' | 'OVERDUE' | 'VOID';

export interface Payment {
  id: number;
  lease_id: number;
  amount_due: number;
  amount_paid: number;
  due_date: string;
  paid_date?: string | null;
  method?: PaymentMethod | null;
  reference_no?: string | null;
  status: PaymentStatus;
  notes?: string | null;
  created_at: string;
  property_id?: number | null;
  property_title?: string | null;
  tenant_id?: number | null;
  tenant_name?: string | null;
}

export type ReminderTone = 'friendly' | 'neutral' | 'firm';
export type ReminderChannel = 'EMAIL' | 'IN_APP';

export interface Reminder {
  id: number;
  payment_id: number;
  tenant_id: number;
  stage: string;
  channel: ReminderChannel;
  tone: ReminderTone;
  message: string;
  ai_generated: boolean;
  status: 'QUEUED' | 'SENT' | 'FAILED';
  sent_at?: string | null;
  error_message?: string | null;
  created_at: string;
  tenant_name?: string | null;
  tenant_email?: string | null;
  property_title?: string | null;
  amount_remaining?: number | null;
  due_date?: string | null;
}

export interface ReminderPreview {
  payment_id: number;
  tenant_id: number;
  tenant_name: string;
  property_title: string;
  amount_remaining: number;
  due_date: string;
  days_overdue: number;
  stage: string;
  tone: ReminderTone;
  channel: ReminderChannel;
  message: string;
  ai_generated: boolean;
}

export interface DashboardOverview {
  summary: {
    total_properties: number;
    occupied_properties: number;
    available_properties: number;
    maintenance_properties: number;
    occupancy_rate: number;
    active_tenants: number;
    rent_collected_this_month: number;
    expected_rent_this_month: number;
    outstanding_dues: number;
    overdue_count: number;
  };
  occupancy_by_type: Array<{
    property_type: string;
    total: number;
    occupied: number;
  }>;
  upcoming_dues: Array<{
    payment_id: number;
    tenant_id: number;
    tenant_name: string;
    property_title: string;
    due_date: string;
    amount_remaining: number;
    status: string;
  }>;
  recent_payments: Array<{
    payment_id: number;
    tenant_name: string;
    property_title: string;
    amount_paid: number;
    paid_date?: string | null;
    method?: string | null;
    status: string;
  }>;
  top_late_payers: Array<{
    tenant_id: number;
    tenant_name: string;
    overdue_count: number;
    total_overdue_amount: number;
    risk_level: string;
  }>;
}

export interface CollectionTrendPoint {
  month: string;
  expected: number;
  collected: number;
}

export interface AgeingBucket {
  bucket: string;
  count: number;
  amount: number;
}
