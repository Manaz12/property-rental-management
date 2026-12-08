import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, MapPin, User } from 'lucide-react';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import type { PropertyDetail } from '../types';

export function PropertyDetailPage() {
  const { id } = useParams();
  const { data, isLoading } = useQuery({
    queryKey: ['property', id],
    queryFn: async () => (await api.get<PropertyDetail>(`/properties/${id}`)).data,
  });

  if (isLoading || !data) {
    return <div className="h-64 bg-white rounded-xl border border-slate-200 animate-pulse" />;
  }

  return (
    <div className="space-y-6">
      <Link to="/properties" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="w-4 h-4" />
        Back to Properties
      </Link>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900">{data.title}</h1>
              <StatusBadge value={data.status} />
            </div>
            <p className="mt-1 text-sm text-slate-500 flex items-center gap-1.5">
              <MapPin className="w-4 h-4" />
              {data.address}, {data.city}, {data.state} {data.postal_code}
            </p>
            {data.description && <p className="mt-3 text-sm text-slate-600">{data.description}</p>}
          </div>
          <div className="text-left sm:text-right">
            <div className="text-2xl font-bold text-slate-900">₹{data.monthly_rent.toLocaleString('en-IN')}/mo</div>
            <div className="text-xs text-slate-500">Deposit: ₹{data.security_deposit.toLocaleString('en-IN')}</div>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900 mb-3">Current Tenant & Lease</h2>
        {data.active_lease ? (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
            <div>
              <div className="text-slate-500 text-xs">Tenant</div>
              <div className="font-semibold text-slate-900 flex items-center gap-1.5 mt-0.5">
                <User className="w-4 h-4 text-indigo-600" />
                {data.active_lease.tenant_name}
              </div>
              <div className="text-xs text-slate-500">{data.active_lease.tenant_email}</div>
            </div>
            <div>
              <div className="text-slate-500 text-xs">Lease Term</div>
              <div className="font-medium text-slate-900 mt-0.5">
                {data.active_lease.start_date} to {data.active_lease.end_date}
              </div>
            </div>
            <div>
              <div className="text-slate-500 text-xs">Rent & Due Day</div>
              <div className="font-medium text-slate-900 mt-0.5">
                ₹{data.active_lease.monthly_rent.toLocaleString('en-IN')} · Day {data.active_lease.due_day_of_month}
              </div>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">No active lease on this property.</p>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900 mb-3">Payment History</h2>
        {data.payment_history.length === 0 ? (
          <p className="text-sm text-slate-500">No payment history recorded.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="px-3 py-2">Due Date</th>
                  <th className="px-3 py-2">Due</th>
                  <th className="px-3 py-2">Paid</th>
                  <th className="px-3 py-2">Paid Date</th>
                  <th className="px-3 py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.payment_history.map((p) => (
                  <tr key={p.id}>
                    <td className="px-3 py-2">{p.due_date}</td>
                    <td className="px-3 py-2">₹{p.amount_due.toLocaleString('en-IN')}</td>
                    <td className="px-3 py-2">₹{p.amount_paid.toLocaleString('en-IN')}</td>
                    <td className="px-3 py-2">{p.paid_date || '-'}</td>
                    <td className="px-3 py-2">
                      <StatusBadge value={p.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
