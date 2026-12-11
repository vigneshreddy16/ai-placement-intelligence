import React, { useCallback, useEffect, useState } from 'react';
import { Calendar, Kanban, Loader2, Save, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/utils';
import type { ApplicationRecord, ApplicationStatus, Opportunity } from '../types';
import { EmptyState } from '../components/common/EmptyState';

const STAGES: { id: ApplicationStatus; label: string; color: string }[] = [
  { id: 'applied', label: 'Applied', color: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
  { id: 'assessment', label: 'Assessment', color: 'bg-amber-50 text-amber-800 border-amber-200' },
  { id: 'interview', label: 'Interview', color: 'bg-violet-50 text-violet-700 border-violet-200' },
  { id: 'selected', label: 'Selected', color: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  { id: 'rejected', label: 'Rejected', color: 'bg-rose-50 text-rose-700 border-rose-200' },
];

function toLocalInputValue(iso: string | null | undefined): string {
  if (!iso) return '';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return '';
  const offsetMs = dt.getTimezoneOffset() * 60000;
  return new Date(dt.getTime() - offsetMs).toISOString().slice(0, 16);
}

export const TrackerPage: React.FC<{
  refreshSignal: number;
  onSelectOpportunity: (opp: Opportunity) => void;
}> = ({ refreshSignal, onSelectOpportunity }) => {
  const [applications, setApplications] = useState<ApplicationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [stageFilter, setStageFilter] = useState<string>('all');
  const [editingNotes, setEditingNotes] = useState<Record<string, string>>({});
  const [editingDates, setEditingDates] = useState<
    Record<string, { applied_at: string; assessment_date: string; interview_date: string }>
  >({});
  const [savingId, setSavingId] = useState<string | null>(null);

  const loadApps = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listApplications();
      setApplications(data);
      const notesMap: Record<string, string> = {};
      const datesMap: Record<string, { applied_at: string; assessment_date: string; interview_date: string }> = {};
      for (const a of data) {
        notesMap[a.id] = a.notes || '';
        datesMap[a.id] = {
          applied_at: toLocalInputValue(a.applied_at),
          assessment_date: toLocalInputValue(a.assessment_date),
          interview_date: toLocalInputValue(a.interview_date),
        };
      }
      setEditingNotes(notesMap);
      setEditingDates(datesMap);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadApps();
  }, [loadApps, refreshSignal]);

  const handleStatusChange = async (app: ApplicationRecord, status: ApplicationStatus) => {
    setSavingId(app.id);
    try {
      await api.updateApplication(app.id, { status });
      await loadApps();
    } finally {
      setSavingId(null);
    }
  };

  const handleSaveNotesAndDates = async (app: ApplicationRecord) => {
    setSavingId(app.id);
    try {
      const dates = editingDates[app.id];
      await api.updateApplication(app.id, {
        notes: editingNotes[app.id] ?? '',
        applied_at: dates?.applied_at ? new Date(dates.applied_at).toISOString() : undefined,
        assessment_date: dates?.assessment_date ? new Date(dates.assessment_date).toISOString() : undefined,
        interview_date: dates?.interview_date ? new Date(dates.interview_date).toISOString() : undefined,
      });
      await loadApps();
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    await api.deleteApplication(id);
    await loadApps();
  };

  const visibleApps =
    stageFilter === 'all' ? applications : applications.filter((a) => a.status === stageFilter);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Application Tracker</h1>
        <p className="mt-1 text-sm text-slate-500">
          Track submitted applications through online assessments, interviews, offers, and notes.
        </p>
      </div>

      {/* Stage Filter Pills */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setStageFilter('all')}
          className={`rounded-xl px-3.5 py-2 text-xs font-semibold border cursor-pointer ${
            stageFilter === 'all'
              ? 'bg-slate-900 text-white border-slate-900'
              : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
          }`}
        >
          All ({applications.length})
        </button>
        {STAGES.map((st) => {
          const count = applications.filter((a) => a.status === st.id).length;
          return (
            <button
              key={st.id}
              type="button"
              onClick={() => setStageFilter(st.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold border cursor-pointer ${
                stageFilter === st.id ? st.color : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {st.label} ({count})
            </button>
          );
        })}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading applications...
        </div>
      ) : visibleApps.length === 0 ? (
        <EmptyState
          icon={<Kanban className="h-6 w-6" />}
          title="No tracked applications yet"
          description="Click 'Mark Applied' on any opportunity card to start tracking assessments, interviews, and notes."
        />
      ) : (
        <div className="space-y-4">
          {visibleApps.map((app) => (
            <div
              key={app.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-indigo-600">
                    {app.opportunity?.company_name || 'Opportunity'}
                  </p>
                  <button
                    type="button"
                    onClick={() => app.opportunity && onSelectOpportunity(app.opportunity)}
                    className="mt-0.5 text-lg font-bold text-slate-900 hover:text-indigo-600 cursor-pointer"
                  >
                    {app.opportunity?.job_role || app.opportunity_id}
                  </button>
                  <div className="mt-1 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5" /> Applied: {formatDateTime(app.applied_at)}
                    </span>
                    {app.opportunity?.application_deadline && (
                      <span>Deadline: {formatDateTime(app.opportunity.application_deadline)}</span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <select
                    value={app.status}
                    disabled={savingId === app.id}
                    onChange={(e) => handleStatusChange(app, e.target.value as ApplicationStatus)}
                    className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
                  >
                    {STAGES.map((st) => (
                      <option key={st.id} value={st.id}>
                        {st.label}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => handleDelete(app.id)}
                    title="Remove from tracker"
                    className="rounded-xl border border-slate-200 p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                    Applied Date
                  </label>
                  <input
                    type="datetime-local"
                    value={editingDates[app.id]?.applied_at ?? ''}
                    onChange={(e) =>
                      setEditingDates({
                        ...editingDates,
                        [app.id]: {
                          applied_at: e.target.value,
                          assessment_date: editingDates[app.id]?.assessment_date ?? '',
                          interview_date: editingDates[app.id]?.interview_date ?? '',
                        },
                      })
                    }
                    className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs text-slate-700"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                    Assessment Date
                  </label>
                  <input
                    type="datetime-local"
                    value={editingDates[app.id]?.assessment_date ?? ''}
                    onChange={(e) =>
                      setEditingDates({
                        ...editingDates,
                        [app.id]: {
                          applied_at: editingDates[app.id]?.applied_at ?? '',
                          assessment_date: e.target.value,
                          interview_date: editingDates[app.id]?.interview_date ?? '',
                        },
                      })
                    }
                    className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs text-slate-700"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                    Interview Date
                  </label>
                  <input
                    type="datetime-local"
                    value={editingDates[app.id]?.interview_date ?? ''}
                    onChange={(e) =>
                      setEditingDates({
                        ...editingDates,
                        [app.id]: {
                          applied_at: editingDates[app.id]?.applied_at ?? '',
                          assessment_date: editingDates[app.id]?.assessment_date ?? '',
                          interview_date: e.target.value,
                        },
                      })
                    }
                    className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs text-slate-700"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  type="text"
                  value={editingNotes[app.id] ?? ''}
                  onChange={(e) => setEditingNotes({ ...editingNotes, [app.id]: e.target.value })}
                  placeholder="Add OA link, referral info, interview round notes..."
                  className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="button"
                  disabled={savingId === app.id}
                  onClick={() => handleSaveNotesAndDates(app)}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
                >
                  <Save className="h-3.5 w-3.5" /> Save Details
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
