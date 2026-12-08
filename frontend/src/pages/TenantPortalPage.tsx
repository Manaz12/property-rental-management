import { useQuery } from '@tanstack/react-query';
import { Bell, Download, FileText, Info } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Lease, PaginatedResponse, Payment, Reminder } from '../types';

export function TenantPortalPage() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const { data: leases } = useQuery({
    queryKey: ['my-leases'],
    queryFn: async () => (await api.get<PaginatedResponse<Lease>>('/leases?page_size=10')).data.items,
  });

  const { data: payments } = useQuery({
    queryKey: ['my-payments'],
    queryFn: async () => (await api.get<PaginatedResponse<Payment>>('/payments?page_size=50')).data.items,
  });

  const { data: reminders } = useQuery({
    queryKey: ['my-reminders'],
    queryFn: async () => (await api.get<PaginatedResponse<Reminder>>('/reminders?page_size=20')).data.items,
  });

  const downloadReceipt = async (paymentId: number) => {
    try {
      const res = await api.get(`/payments/${paymentId}/receipt`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `receipt_${paymentId}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(getErrorMessage(err), 'error');
    }
  };

  const activeLease = leases?.find((l) => l.status === 'ACTIVE') || leases?.[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Tenant Portal</h1>
        <p className="text-sm text-slate-500">View your lease details, upcoming dues, payment receipts, and notifications.</p>
      </div>

      {/* Lease Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex items-center gap-2 text-base font-semibold text-slate-900 mb-3">
          <FileText className="w-5 h-5 text-indigo-600" />
          My Lease
        </div>
        {activeLease ? (
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-sm">
            <div>
              <div className="text-xs text-slate-500">Property</div>
              <div className="font-semibold text-slate-900 mt-0.5">{activeLease.property_title}</div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Lease Period</div>
              <div className="font-medium text-slate-900 mt-0.5">
                {activeLease.start_date} → {activeLease.end_date}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Monthly Rent</div>
              <div className="font-semibold text-slate-900 mt-0.5">
                ₹{activeLease.monthly_rent.toLocaleString('en-IN')} (Due day {activeLease.due_day_of_month})
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Status</div>
              <div className="mt-0.5">
                <StatusBadge value={activeLease.status} />
              </div>
            </div>
          </div>
        ) : (
          <div className="flex items-start gap-3 p-4 rounded-lg bg-indigo-50 border border-indigo-200 text-sm text-indigo-900">
            <Info className="w-5 h-5 text-indigo-600 shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold">No lease linked to your account yet</div>
              <p className="mt-0.5 text-indigo-800">
                Ask your landlord / property manager to add you as a tenant using your exact email (
                <span className="font-mono font-semibold">{user?.email}</span>) and create an active lease. Your lease, invoices, and PDF receipts will appear here automatically.
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Payments */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-semibold text-slate-900">My Rent Invoices & Receipts</h2>
        </div>
        {!payments || payments.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No invoices found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="px-4 py-3">Due Date</th>
                  <th className="px-4 py-3">Amount Due</th>
                  <th className="px-4 py-3">Paid</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Receipt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-3">{p.due_date}</td>
                    <td className="px-4 py-3 font-medium">₹{p.amount_due.toLocaleString('en-IN')}</td>
                    <td className="px-4 py-3 text-emerald-700">₹{p.amount_paid.toLocaleString('en-IN')}</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={p.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => downloadReceipt(p.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium"
                      >
                        <Download className="w-3.5 h-3.5" />
                        PDF
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Reminders */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex items-center gap-2 text-base font-semibold text-slate-900 mb-3">
          <Bell className="w-5 h-5 text-indigo-600" />
          Notifications & Reminders
        </div>
        {!reminders || reminders.length === 0 ? (
          <p className="text-sm text-slate-500">No notifications received.</p>
        ) : (
          <div className="space-y-3">
            {reminders.map((r) => (
              <div key={r.id} className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-sm">
                <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                  <span>{r.stage}</span>
                  <span>{new Date(r.created_at).toLocaleDateString()}</span>
                </div>
                <p className="text-slate-800">{r.message}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
