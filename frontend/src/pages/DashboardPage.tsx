import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  DollarSign,
  Plus,
  Sparkles,
  Trash2,
  TrendingUp,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../api/client';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { StatusBadge } from '../components/StatusBadge';
import { useToast } from '../context/ToastContext';
import type { AgeingBucket, CollectionTrendPoint, DashboardOverview } from '../types';

export function DashboardPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();
  const [confirmClearOpen, setConfirmClearOpen] = useState(false);

  const { data: overview, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: async () => (await api.get<DashboardOverview>('/dashboard/summary')).data,
  });

  const clearMutation = useMutation({
    mutationFn: async () => (await api.post('/dashboard/clear-data')).data,
    onSuccess: () => {
      queryClient.invalidateQueries();
      showToast('Sample data cleared. Ready for your real properties!', 'success');
      setConfirmClearOpen(false);
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const { data: trend = [] } = useQuery({
    queryKey: ['dashboard-trend'],
    queryFn: async () => (await api.get<CollectionTrendPoint[]>('/dashboard/collection-trend?months=6')).data,
  });

  const { data: ageing = [] } = useQuery({
    queryKey: ['dashboard-ageing'],
    queryFn: async () => (await api.get<AgeingBucket[]>('/dashboard/ageing')).data,
  });

  if (isLoading || !overview) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-48 bg-slate-200 rounded" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-28 bg-slate-200 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  const { summary } = overview;

  const kpis = [
    {
      label: 'Total Properties',
      value: summary.total_properties,
      sub: `${summary.available_properties} available · ${summary.maintenance_properties} maintenance`,
      icon: Building2,
      color: 'bg-indigo-50 text-indigo-600',
    },
    {
      label: 'Occupancy Rate',
      value: `${summary.occupancy_rate}%`,
      sub: `${summary.occupied_properties} of ${summary.total_properties} occupied`,
      icon: TrendingUp,
      color: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: 'Active Tenants',
      value: summary.active_tenants,
      sub: 'With active lease agreements',
      icon: Users,
      color: 'bg-sky-50 text-sky-600',
    },
    {
      label: 'Collected This Month',
      value: `₹${summary.rent_collected_this_month.toLocaleString('en-IN')}`,
      sub: `Expected: ₹${summary.expected_rent_this_month.toLocaleString('en-IN')}`,
      icon: CheckCircle2,
      color: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: 'Outstanding Dues',
      value: `₹${summary.outstanding_dues.toLocaleString('en-IN')}`,
      sub: 'Pending, partial & overdue',
      icon: DollarSign,
      color: 'bg-amber-50 text-amber-600',
    },
    {
      label: 'Overdue Invoices',
      value: summary.overdue_count,
      sub: 'Requires follow-up / reminder',
      icon: AlertCircle,
      color: 'bg-rose-50 text-rose-600',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Portfolio Dashboard</h1>
          <p className="text-sm text-slate-500">Real-time overview of occupancy, rent collections, and overdue risk.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/properties"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" />
            Properties
          </Link>
          <Link
            to="/tenants"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" />
            Tenants
          </Link>
          <Link
            to="/leases"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" />
            Leases
          </Link>
          <Link
            to="/reminders"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-indigo-700 text-xs font-semibold"
          >
            <Sparkles className="w-3.5 h-3.5" />
            AI Reminders
          </Link>
          {summary.total_properties > 0 && (
            <button
              onClick={() => setConfirmClearOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-rose-50 border border-rose-200 hover:bg-rose-100 text-rose-700 text-xs font-semibold"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Clear Sample Data
            </button>
          )}
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-slate-500">{kpi.label}</span>
                <div className={`p-2 rounded-lg ${kpi.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">{kpi.value}</div>
              <div className="mt-1 text-xs text-slate-500">{kpi.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Monthly Collection vs Expected</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="expected" name="Expected (₹)" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="collected" name="Collected (₹)" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Occupancy by Property Type</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.occupancy_by_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="property_type" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="total" name="Total Units" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="occupied" name="Occupied" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Ageing + Top Late Payers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Overdue Ageing Buckets</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ageing}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="bucket" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="amount" name="Overdue Amount (₹)" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Top Late Payers & Risk</h2>
          {overview.top_late_payers.length === 0 ? (
            <p className="text-sm text-slate-500">No overdue tenants right now.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {overview.top_late_payers.map((lp) => (
                <div key={lp.tenant_id} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium text-slate-900">{lp.tenant_name}</div>
                    <div className="text-xs text-slate-500">{lp.overdue_count} overdue invoice(s)</div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm font-semibold text-rose-600">
                      ₹{lp.total_overdue_amount.toLocaleString('en-IN')}
                    </span>
                    <StatusBadge value={lp.risk_level} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Upcoming Dues & Recent Payments */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Upcoming & Overdue Dues</h2>
          {overview.upcoming_dues.length === 0 ? (
            <p className="text-sm text-slate-500">All dues are settled.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {overview.upcoming_dues.map((item) => (
                <div key={item.payment_id} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium text-slate-900">{item.tenant_name}</div>
                    <div className="text-xs text-slate-500">
                      {item.property_title} · Due {item.due_date}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm font-semibold text-slate-900">
                      ₹{item.amount_remaining.toLocaleString('en-IN')}
                    </span>
                    <StatusBadge value={item.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Recent Payments</h2>
          {overview.recent_payments.length === 0 ? (
            <p className="text-sm text-slate-500">No payments recorded yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {overview.recent_payments.map((rp) => (
                <div key={rp.payment_id} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium text-slate-900">{rp.tenant_name}</div>
                    <div className="text-xs text-slate-500">
                      {rp.property_title} · {rp.paid_date || 'N/A'} ({rp.method || 'N/A'})
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm font-semibold text-emerald-600">
                      +₹{rp.amount_paid.toLocaleString('en-IN')}
                    </span>
                    <StatusBadge value={rp.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      <ConfirmDialog
        open={confirmClearOpen}
        title="Clear All Sample Data?"
        description="This removes all existing properties, tenants, leases, payments, and reminders so you can start fresh with your own real portfolio."
        confirmLabel="Yes, Clear All Data"
        loading={clearMutation.isPending}
        onConfirm={() => clearMutation.mutate()}
        onCancel={() => setConfirmClearOpen(false)}
      />
    </div>
  );
}
