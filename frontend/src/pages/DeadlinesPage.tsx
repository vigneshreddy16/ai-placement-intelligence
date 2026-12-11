import React, { useCallback, useEffect, useState } from 'react';
import { BellRing, Clock, ExternalLink, Loader2, Play, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime, formatRelativeDeadline } from '../lib/utils';
import type { Opportunity, Reminder } from '../types';
import { EligibilityBadge } from '../components/opportunities/EligibilityBadge';

export const DeadlinesPage: React.FC<{
  refreshSignal: number;
  onSelectOpportunity: (opp: Opportunity) => void;
}> = ({ refreshSignal, onSelectOpportunity }) => {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [loading, setLoading] = useState(true);
  const [dispatchInfo, setDispatchInfo] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [opps, rems] = await Promise.all([
        api.listOpportunities({ sort_by: 'nearest_deadline' }),
        api.listReminders(),
      ]);
      setOpportunities(opps.filter((o) => o.application_deadline !== null));
      setReminders(rems);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, refreshSignal]);

  const handleDispatchDue = async () => {
    const res = await api.dispatchDueReminders();
    setDispatchInfo(`Processed ${res.dispatched} due reminder(s) across configured channels.`);
    await load();
  };

  const handleDeleteReminder = async (id: string) => {
    await api.deleteReminder(id);
    await load();
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Deadline Center</h1>
          <p className="mt-1 text-sm text-slate-500">
            Countdown timeline sorted by nearest deadline, plus automated 48h, 6h, and custom reminders.
          </p>
        </div>
        <button
          type="button"
          onClick={handleDispatchDue}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
        >
          <Play className="h-3.5 w-3.5 text-indigo-600" /> Run Due Reminder Sweep
        </button>
      </div>

      {dispatchInfo && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-sm text-indigo-800">
          {dispatchInfo}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading deadlines...
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Upcoming Deadlines Timeline */}
          <div className="lg:col-span-2 space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">
              Upcoming Application Deadlines
            </h2>
            {opportunities.map((opp) => {
              const rel = formatRelativeDeadline(opp.application_deadline);
              return (
                <div
                  key={opp.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold uppercase text-indigo-600">{opp.company_name}</span>
                      <EligibilityBadge status={opp.eligibility?.status} />
                    </div>
                    <button
                      type="button"
                      onClick={() => onSelectOpportunity(opp)}
                      className="mt-1 block text-left text-base font-bold text-slate-900 hover:text-indigo-600 cursor-pointer"
                    >
                      {opp.job_role}
                    </button>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Closes: {formatDateTime(opp.application_deadline)}
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <span
                      className={`inline-flex items-center gap-1 rounded-xl px-3 py-1.5 text-xs font-bold ${
                        rel.urgency === 'critical'
                          ? 'bg-rose-50 text-rose-700'
                          : rel.urgency === 'soon'
                          ? 'bg-amber-50 text-amber-800'
                          : rel.urgency === 'passed'
                          ? 'bg-slate-100 text-slate-500'
                          : 'bg-emerald-50 text-emerald-700'
                      }`}
                    >
                      <Clock className="h-3.5 w-3.5" /> {rel.label}
                    </span>
                    {opp.application_link && (
                      <a
                        href={opp.application_link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="rounded-xl bg-indigo-600 p-2 text-white hover:bg-indigo-700"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </a>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Scheduled Reminders Queue */}
          <div className="space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <BellRing className="h-4 w-4 text-indigo-600" /> Scheduled Reminders ({reminders.length})
            </h2>
            <div className="space-y-3">
              {reminders.map((rem) => (
                <div
                  key={rem.id}
                  className="rounded-2xl border border-slate-200 bg-white p-4 text-xs space-y-1.5 shadow-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="rounded-md bg-indigo-50 px-2 py-0.5 font-bold uppercase text-indigo-700">
                      {rem.reminder_type}
                    </span>
                    <div className="flex items-center gap-2">
                      <span
                        className={`font-semibold capitalize ${
                          rem.status === 'sent' ? 'text-emerald-600' : 'text-amber-600'
                        }`}
                      >
                        {rem.status}
                      </span>
                      <button
                        type="button"
                        onClick={() => handleDeleteReminder(rem.id)}
                        className="text-slate-400 hover:text-rose-600 cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                  <p className="font-bold text-slate-900 text-sm">
                    {rem.company_name} — {rem.job_role}
                  </p>
                  <p className="text-slate-500">Trigger: {formatDateTime(rem.trigger_at)}</p>
                  {rem.custom_note && <p className="text-slate-700 italic">&ldquo;{rem.custom_note}&rdquo;</p>}
                </div>
              ))}
              {reminders.length === 0 && (
                <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-6 text-center text-xs text-slate-500">
                  No reminders queued yet. Open any opportunity&apos;s Details modal to schedule custom reminders.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
