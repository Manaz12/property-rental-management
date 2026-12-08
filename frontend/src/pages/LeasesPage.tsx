import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FileText, Plus, XCircle } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { StatusBadge } from '../components/StatusBadge';
import { useToast } from '../context/ToastContext';
import type { Lease, PaginatedResponse, Property, Tenant } from '../types';

export function LeasesPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const [statusFilter, setStatusFilter] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [endTarget, setEndTarget] = useState<Lease | null>(null);

  const [form, setForm] = useState({
    property_id: 0,
    tenant_id: 0,
    start_date: new Date().toISOString().slice(0, 10),
    end_date: new Date(Date.now() + 365 * 86400000).toISOString().slice(0, 10),
    monthly_rent: 2000,
    due_day_of_month: 1,
    deposit_paid: 4000,
  });

  const { data, isLoading } = useQuery({
    queryKey: ['leases', statusFilter],
    queryFn: async () => {
      const params = new URLSearchParams({ page_size: '50' });
      if (statusFilter) params.set('status', statusFilter);
      return (await api.get<PaginatedResponse<Lease>>(`/leases?${params}`)).data;
    },
  });

  const { data: availProps } = useQuery({
    queryKey: ['available-properties'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Property>>('/properties?status=AVAILABLE&page_size=50')).data.items,
  });

  const { data: tenantsList } = useQuery({
    queryKey: ['all-tenants-select'],
    queryFn: async () => (await api.get<PaginatedResponse<Tenant>>('/tenants?page_size=50')).data.items,
  });

  const createMutation = useMutation({
    mutationFn: async () => (await api.post('/leases', form)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leases'] });
      queryClient.invalidateQueries({ queryKey: ['available-properties'] });
      queryClient.invalidateQueries({ queryKey: ['properties'] });
      showToast('Lease created and property marked OCCUPIED', 'success');
      setModalOpen(false);
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const endMutation = useMutation({
    mutationFn: async (id: number) => (await api.post(`/leases/${id}/end`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leases'] });
      queryClient.invalidateQueries({ queryKey: ['available-properties'] });
      queryClient.invalidateQueries({ queryKey: ['properties'] });
      showToast('Lease ended and property marked AVAILABLE', 'success');
      setEndTarget(null);
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const openModal = () => {
    const firstProp = availProps?.[0];
    const firstTenant = tenantsList?.[0];
    setForm({
      ...form,
      property_id: firstProp?.id || 0,
      tenant_id: firstTenant?.id || 0,
      monthly_rent: firstProp?.monthly_rent || 2000,
      deposit_paid: firstProp?.security_deposit || 4000,
    });
    setModalOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Leases</h1>
          <p className="text-sm text-slate-500">Assign tenants to available properties and manage lease lifecycles.</p>
        </div>
        <button
          onClick={openModal}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold"
        >
          <Plus className="w-4 h-4" />
          New Lease
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 flex gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Lease Statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="ENDED">Ended</option>
          <option value="TERMINATED">Terminated</option>
        </select>
      </div>

      {isLoading ? (
        <div className="h-48 bg-white rounded-xl border border-slate-200 animate-pulse" />
      ) : !data || data.items.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center">
          <FileText className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <div className="font-medium text-slate-900">No leases found</div>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="px-4 py-3">Property</th>
                  <th className="px-4 py-3">Tenant</th>
                  <th className="px-4 py-3">Term</th>
                  <th className="px-4 py-3">Monthly Rent</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((l) => (
                  <tr key={l.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-900">{l.property_title}</td>
                    <td className="px-4 py-3 text-slate-600">
                      <div>{l.tenant_name}</div>
                      <div className="text-xs text-slate-400">{l.tenant_email}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {l.start_date} → {l.end_date}
                    </td>
                    <td className="px-4 py-3 font-semibold text-slate-900">
                      ₹{l.monthly_rent.toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={l.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      {l.status === 'ACTIVE' && (
                        <button
                          onClick={() => setEndTarget(l)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold bg-rose-50 text-rose-700 hover:bg-rose-100"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          End Lease
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50">
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Create New Lease</h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                createMutation.mutate();
              }}
              className="space-y-3"
            >
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Property (Available)</label>
                <select
                  required
                  value={form.property_id}
                  onChange={(e) => {
                    const pid = Number(e.target.value);
                    const p = availProps?.find((x) => x.id === pid);
                    setForm({
                      ...form,
                      property_id: pid,
                      monthly_rent: p?.monthly_rent || form.monthly_rent,
                      deposit_paid: p?.security_deposit || form.deposit_paid,
                    });
                  }}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                >
                  <option value={0}>Select property...</option>
                  {availProps?.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title} (₹{p.monthly_rent.toLocaleString('en-IN')}/mo)
                    </option>
                  ))}
                </select>
                {(!availProps || availProps.length === 0) && (
                  <p className="mt-1 text-xs text-amber-700">
                    No available properties found.{' '}
                    <Link to="/properties" onClick={() => setModalOpen(false)} className="font-semibold underline">
                      Add a property first →
                    </Link>
                  </p>
                )}
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Tenant</label>
                <select
                  required
                  value={form.tenant_id}
                  onChange={(e) => setForm({ ...form, tenant_id: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                >
                  <option value={0}>Select tenant...</option>
                  {tenantsList?.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.full_name} ({t.email})
                    </option>
                  ))}
                </select>
                {(!tenantsList || tenantsList.length === 0) && (
                  <p className="mt-1 text-xs text-amber-700">
                    No tenants added yet.{' '}
                    <Link to="/tenants" onClick={() => setModalOpen(false)} className="font-semibold underline">
                      Add a tenant first →
                    </Link>
                  </p>
                )}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Start Date</label>
                  <input
                    type="date"
                    required
                    value={form.start_date}
                    onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">End Date</label>
                  <input
                    type="date"
                    required
                    value={form.end_date}
                    onChange={(e) => setForm({ ...form, end_date: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Rent (₹)</label>
                  <input
                    type="number"
                    required
                    min={1}
                    value={form.monthly_rent}
                    onChange={(e) => setForm({ ...form, monthly_rent: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Due Day (1-28)</label>
                  <input
                    type="number"
                    required
                    min={1}
                    max={28}
                    value={form.due_day_of_month}
                    onChange={(e) => setForm({ ...form, due_day_of_month: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Deposit (₹)</label>
                  <input
                    type="number"
                    required
                    min={0}
                    value={form.deposit_paid}
                    onChange={(e) => setForm({ ...form, deposit_paid: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-lg text-sm bg-slate-100 text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createMutation.isPending || !form.property_id || !form.tenant_id}
                  className="px-4 py-2 rounded-lg text-sm font-semibold bg-indigo-600 text-white disabled:opacity-50"
                >
                  Create Lease
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={!!endTarget}
        title="End Active Lease"
        description={`End lease for "${endTarget?.property_title}" (${endTarget?.tenant_name})? The property will become AVAILABLE.`}
        confirmLabel="End Lease"
        loading={endMutation.isPending}
        onConfirm={() => endTarget && endMutation.mutate(endTarget.id)}
        onCancel={() => setEndTarget(null)}
      />
    </div>
  );
}
