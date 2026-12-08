import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Play, RefreshCw, Send, Sparkles } from 'lucide-react';
import { api, getErrorMessage } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import { useToast } from '../context/ToastContext';
import type {
  PaginatedResponse,
  Payment,
  Reminder,
  ReminderChannel,
  ReminderPreview,
  ReminderTone,
} from '../types';

export function RemindersPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const [selectedPaymentId, setSelectedPaymentId] = useState<number>(0);
  const [tone, setTone] = useState<ReminderTone>('friendly');
  const [channel, setChannel] = useState<ReminderChannel>('EMAIL');
  const [preview, setPreview] = useState<ReminderPreview | null>(null);
  const [editedMessage, setEditedMessage] = useState('');

  const { data: unpaidPayments } = useQuery({
    queryKey: ['unpaid-payments-for-reminders'],
    queryFn: async () => {
      const [overdue, pending, partial] = await Promise.all([
        api.get<PaginatedResponse<Payment>>('/payments?status=OVERDUE&page_size=50'),
        api.get<PaginatedResponse<Payment>>('/payments?status=PENDING&page_size=50'),
        api.get<PaginatedResponse<Payment>>('/payments?status=PARTIAL&page_size=50'),
      ]);
      return [...overdue.data.items, ...partial.data.items, ...pending.data.items];
    },
  });

  const { data: remindersData, isLoading } = useQuery({
    queryKey: ['reminders'],
    queryFn: async () => (await api.get<PaginatedResponse<Reminder>>('/reminders?page_size=50')).data,
  });

  const previewMutation = useMutation({
    mutationFn: async () => {
      const pid = selectedPaymentId || unpaidPayments?.[0]?.id;
      if (!pid) throw new Error('Select an unpaid payment first');
      return (
        await api.post<ReminderPreview>('/reminders/preview', {
          payment_id: pid,
          tone,
          channel,
        })
      ).data;
    },
    onSuccess: (res) => {
      setPreview(res);
      setEditedMessage(res.message);
      showToast(
        res.ai_generated ? 'Generated personalized message with Gemini' : 'Generated message with template fallback',
        'info',
      );
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const queueAndSendMutation = useMutation({
    mutationFn: async () => {
      if (!preview) throw new Error('Generate a preview first');
      const queued = (
        await api.post<Reminder>('/reminders/queue', {
          payment_id: preview.payment_id,
          tone,
          channel,
        })
      ).data;
      if (editedMessage !== queued.message) {
        await api.put(`/reminders/${queued.id}`, { message: editedMessage, tone });
      }
      return (await api.post<Reminder>(`/reminders/${queued.id}/send`)).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reminders'] });
      setPreview(null);
      setEditedMessage('');
      showToast('Reminder dispatched (recorded in log & in-app notifications)', 'success');
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const runAllMutation = useMutation({
    mutationFn: async () => (await api.post('/reminders/run?auto_send=true')).data,
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['reminders'] });
      showToast(
        `Daily job complete: ${res.created_count} created, ${res.sent_count} sent, ${res.skipped_count} skipped`,
        'success',
      );
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  const sendExistingMutation = useMutation({
    mutationFn: async (id: number) => (await api.post(`/reminders/${id}/send`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reminders'] });
      showToast('Reminder sent', 'success');
    },
    onError: (err) => showToast(getErrorMessage(err), 'error'),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-indigo-600" />
            AI Rent Reminders
          </h1>
          <p className="text-sm text-slate-500">
            Preview, customize tone, and send personalized rent reminders powered by Gemini with deterministic guardrails.
          </p>
        </div>
        <button
          onClick={() => runAllMutation.mutate()}
          disabled={runAllMutation.isPending}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold"
        >
          <Play className="w-4 h-4" />
          {runAllMutation.isPending ? 'Running Job...' : 'Send All Due (Run Job)'}
        </button>
      </div>

      {/* Preview Builder */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Compose & Preview Reminder</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-700 mb-1">Unpaid / Overdue Invoice</label>
            <select
              value={selectedPaymentId || unpaidPayments?.[0]?.id || 0}
              onChange={(e) => setSelectedPaymentId(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              {!unpaidPayments || unpaidPayments.length === 0 ? (
                <option value={0}>No unpaid invoices available</option>
              ) : (
                unpaidPayments.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.tenant_name} — {p.property_title} (₹{(p.amount_due - p.amount_paid).toLocaleString('en-IN')} · {p.status})
                  </option>
                ))
              )}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Tone</label>
            <select
              value={tone}
              onChange={(e) => setTone(e.target.value as ReminderTone)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="friendly">Friendly</option>
              <option value="neutral">Neutral</option>
              <option value="firm">Firm</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Channel</label>
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value as ReminderChannel)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="EMAIL">Email (Log / In-App)</option>
              <option value="IN_APP">In-App Notification</option>
            </select>
          </div>
        </div>

        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => previewMutation.mutate()}
            disabled={previewMutation.isPending || !unpaidPayments?.length}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            {previewMutation.isPending ? 'Generating...' : 'Generate AI Preview'}
          </button>
          {preview && (
            <button
              type="button"
              onClick={() => previewMutation.mutate()}
              disabled={previewMutation.isPending}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50"
            >
              <RefreshCw className="w-4 h-4" />
              Regenerate
            </button>
          )}
        </div>

        {preview && (
          <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="font-semibold text-slate-700">
                To: {preview.tenant_name} · {preview.property_title} · Stage: {preview.stage}
              </div>
              <span
                className={`px-2 py-0.5 rounded font-semibold ${
                  preview.ai_generated ? 'bg-indigo-100 text-indigo-700' : 'bg-slate-200 text-slate-700'
                }`}
              >
                {preview.ai_generated ? 'Gemini AI' : 'Template Fallback'}
              </span>
            </div>
            <textarea
              rows={4}
              value={editedMessage}
              onChange={(e) => setEditedMessage(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white focus:ring-2 focus:ring-indigo-500 outline-none"
            />
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => queueAndSendMutation.mutate()}
                disabled={queueAndSendMutation.isPending}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold"
              >
                <Send className="w-4 h-4" />
                {queueAndSendMutation.isPending ? 'Sending...' : 'Send Now'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* History Log */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-semibold text-slate-900">Reminder History Log</h2>
        </div>
        {isLoading ? (
          <div className="h-40 animate-pulse bg-slate-50" />
        ) : !remindersData || remindersData.items.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No reminders generated yet.</div>
        ) : (
          <div className="divide-y divide-slate-100">
            {remindersData.items.map((r) => (
              <div key={r.id} className="p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                <div className="space-y-1 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-sm text-slate-900">{r.tenant_name}</span>
                    <span className="text-xs text-slate-500">({r.property_title})</span>
                    <StatusBadge value={r.status} />
                    <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-medium">
                      {r.stage} · {r.tone}
                    </span>
                    <span className="text-[11px] px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-medium">
                      {r.ai_generated ? 'Gemini AI' : 'Template'}
                    </span>
                  </div>
                  <p className="text-sm text-slate-700">{r.message}</p>
                  <div className="text-xs text-slate-400">
                    Channel: {r.channel} · Created: {new Date(r.created_at).toLocaleString()}
                    {r.sent_at && ` · Sent: ${new Date(r.sent_at).toLocaleString()}`}
                  </div>
                </div>
                {r.status === 'QUEUED' && (
                  <button
                    onClick={() => sendExistingMutation.mutate(r.id)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100 text-xs font-semibold shrink-0"
                  >
                    <Send className="w-3.5 h-3.5" />
                    Send Now
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
