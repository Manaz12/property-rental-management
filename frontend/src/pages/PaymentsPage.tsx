import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CalendarPlus, CreditCard, DollarSign, Download, FileDown } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import { useToast } from '../context/ToastContext';
import type { PaginatedResponse, Payment, PaymentMethod } from '../types';

export function PaymentsPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const [statusFilter, setStatusFilter] = useState('');
  const [monthFilter, setMonthFilter] = useState('');
  const [page, setPage] = useState(1);

  const [recordTarget, setRecordTarget] = useState<Payment | null>(null);
  const [recordForm, setRecordForm] = useState({
    amount_paid: 0,
    method: 'BANK_TRANSFER' as PaymentMethod,
    reference_no: '',
    notes: '',
  });

  const { data, isLoading } = useQuery({
    queryKey: ['payments', statusFilter, monthFilter, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: '15' });
      if (statusFilter) params.set('status', statusFilter);
      if (monthFilter) params.set('month', monthFilter);
      return (await api.get<PaginatedResponse<Payment>>(`/payments?${params}`)).data;
    },
  });

  const generateDuesMutation = useMutation({
    mutationFn: async () => (await api.post('/payments/generate-dues')).data,
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['payments'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] });
      showToast(`Generated ${res.created_count} dues (${res.overdue_updated_count} marked overdue)`, 'success');
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const recordMutation = useMutation({
    mutationFn: async () => {
      if (!recordTarget) return;
      return (await api.post(`/payments/${recordTarget.id}/record`, recordForm)).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['payments'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] });
      showToast('Payment recorded', 'success');
      setRecordTarget(null);
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const downloadFile = async (url: string, filename: string) => {
    try {
      const res = await api.get(url, { responseType: 'blob' });
      const blobUrl = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(blobUrl);
    } catch (err) {
      showToast(getErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Payments & Receipts</h1>
          <p className="text-sm text-slate-500">Track rent invoices, record full or partial payments, and download PDF receipts.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => downloadFile('/payments/export', 'payments_export.csv')}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-medium"
          >
            <FileDown className="w-4 h-4" />
            Export CSV
          </button>
          <button
            onClick={() => generateDuesMutation.mutate()}
            disabled={generateDuesMutation.isPending}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold"
          >
            <CalendarPlus className="w-4 h-4" />
            {generateDuesMutation.isPending ? 'Generating...' : 'Generate Monthly Dues'}
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap gap-3">
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="PARTIAL">Partial</option>
          <option value="OVERDUE">Overdue</option>
          <option value="PAID">Paid</option>
          <option value="VOID">Void</option>
        </select>
        <input
          type="month"
          value={monthFilter}
          onChange={(e) => {
            setMonthFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        />
        {monthFilter && (
          <button
            onClick={() => setMonthFilter('')}
            className="text-xs font-medium text-indigo-600 hover:underline px-2"
          >
            Clear month
          </button>
        )}
      </div>

      {isLoading ? (
        <div className="h-48 bg-white rounded-xl border border-slate-200 animate-pulse" />
      ) : !data || data.items.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center">
          <CreditCard className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <div className="font-medium text-slate-900">No payments found</div>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="px-4 py-3">Tenant & Property</th>
                  <th className="px-4 py-3">Due Date</th>
                  <th className="px-4 py-3">Due</th>
                  <th className="px-4 py-3">Paid</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">{p.tenant_name}</div>
                      <div className="text-xs text-slate-500">{p.property_title}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{p.due_date}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">₹{p.amount_due.toLocaleString('en-IN')}</td>
                    <td className="px-4 py-3 text-emerald-700 font-medium">₹{p.amount_paid.toLocaleString('en-IN')}</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={p.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        {p.status !== 'PAID' && p.status !== 'VOID' && (
                          <button
                            onClick={() => {
                              setRecordTarget(p);
                              setRecordForm({
                                amount_paid: Math.max(0, p.amount_due - p.amount_paid),
                                method: 'BANK_TRANSFER',
                                reference_no: '',
                                notes: '',
                              });
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100 text-xs font-semibold"
                          >
                            <DollarSign className="w-3.5 h-3.5" />
                            Record
                          </button>
                        )}
                        <button
                          onClick={() => downloadFile(`/payments/${p.id}/receipt`, `receipt_${p.id}.pdf`)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-medium"
                        >
                          <Download className="w-3.5 h-3.5" />
                          PDF
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500">
            <span>
              Page {data.page} of {data.total_pages} ({data.total} total)
            </span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1.5 rounded border border-slate-300 bg-white disabled:opacity-50"
              >
                Previous
              </button>
              <button
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1.5 rounded border border-slate-300 bg-white disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {recordTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-1">Record Payment</h2>
            <p className="text-xs text-slate-500 mb-4">
              {recordTarget.tenant_name} · {recordTarget.property_title}
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                recordMutation.mutate();
              }}
              className="space-y-3"
            >
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Amount Paid (₹)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  min={0.01}
                  value={recordForm.amount_paid}
                  onChange={(e) => setRecordForm({ ...recordForm, amount_paid: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Method</label>
                <select
                  value={recordForm.method}
                  onChange={(e) => setRecordForm({ ...recordForm, method: e.target.value as PaymentMethod })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                >
                  <option value="BANK_TRANSFER">Bank Transfer</option>
                  <option value="UPI">UPI</option>
                  <option value="CARD">Card</option>
                  <option value="CASH">Cash</option>
                  <option value="CHEQUE">Cheque</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Reference No.</label>
                <input
                  value={recordForm.reference_no}
                  onChange={(e) => setRecordForm({ ...recordForm, reference_no: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  placeholder="TXN-12345"
                />
              </div>
              <div className="flex justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setRecordTarget(null)}
                  className="px-4 py-2 rounded-lg text-sm bg-slate-100 text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={recordMutation.isPending}
                  className="px-4 py-2 rounded-lg text-sm font-semibold bg-emerald-600 text-white"
                >
                  Confirm Payment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
