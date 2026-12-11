import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  BellPlus,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  Loader2,
  X,
  XCircle,
} from 'lucide-react';
import { api, ApiError } from '../../lib/api';
import { formatDateTime, formatOpportunityType } from '../../lib/utils';
import type { Opportunity } from '../../types';
import { EligibilityBadge } from './EligibilityBadge';

interface OpportunityDetailModalProps {
  opportunityId: string | null;
  onClose: () => void;
  onUpdated: () => void;
}

export const OpportunityDetailModal: React.FC<OpportunityDetailModalProps> = ({
  opportunityId,
  onClose,
  onUpdated,
}) => {
  const [opp, setOpp] = useState<Opportunity | null>(null);
  const [loading, setLoading] = useState(false);
  const [reminderAt, setReminderAt] = useState('');
  const [reminderNote, setReminderNote] = useState('');
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!opportunityId) {
      setOpp(null);
      return;
    }
    setLoading(true);
    setStatusMsg(null);
    setErrorMsg(null);
    api
      .getOpportunity(opportunityId)
      .then((data) => setOpp(data))
      .catch(() => {
        setOpp(null);
        setErrorMsg('Failed to load opportunity details.');
      })
      .finally(() => setLoading(false));
  }, [opportunityId]);

  if (!opportunityId) return null;

  const handleMarkApplied = async () => {
    if (!opp) return;
    setErrorMsg(null);
    try {
      await api.upsertApplication({ opportunity_id: opp.id, status: 'applied' });
      setStatusMsg('Application recorded in your Application Tracker.');
      const refreshed = await api.getOpportunity(opp.id);
      setOpp(refreshed);
      onUpdated();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Failed to update application status.');
    }
  };

  const handleCreateCustomReminder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!opp || !reminderAt) return;
    setErrorMsg(null);
    try {
      await api.createCustomReminder({
        opportunity_id: opp.id,
        trigger_at: new Date(reminderAt).toISOString(),
        custom_note: reminderNote || undefined,
      });
      setReminderAt('');
      setReminderNote('');
      setStatusMsg('Custom deadline reminder scheduled.');
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Failed to schedule reminder.');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
      <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white shadow-2xl">
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              {opp ? `${opp.company_name} — ${opp.job_role}` : 'Opportunity Details'}
            </h2>
            {opp && (
              <p className="text-xs text-slate-500">
                Extraction mode: <span className="font-semibold">{opp.extraction_mode}</span> · Confidence{' '}
                {Math.round(opp.extraction_confidence * 100)}%
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {loading || !opp ? (
          <div className="flex items-center justify-center py-20 text-slate-500">
            <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading opportunity intelligence...
          </div>
        ) : (
          <div className="space-y-6 p-6">
            {statusMsg && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
                {statusMsg}
              </div>
            )}
            {errorMsg && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
                {errorMsg}
              </div>
            )}

            {opp.has_deadline_conflict && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
                <div className="flex items-center gap-2 text-sm font-bold text-amber-900">
                  <AlertTriangle className="h-4 w-4" /> Conflicting Deadlines Detected Across Sources
                </div>
                <ul className="mt-2 space-y-1 text-xs text-amber-800">
                  {opp.conflicting_deadlines.map((c, idx) => (
                    <li key={idx}>
                      • <strong>{c.source}:</strong> {formatDateTime(c.deadline)}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Eligibility Breakdown */}
            <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <EligibilityBadge status={opp.eligibility?.status} size="md" />
                  <span className="text-sm font-semibold text-slate-800">
                    Rule-Based Eligibility Breakdown
                  </span>
                </div>
                {opp.eligibility && (
                  <span className="text-xs font-semibold text-slate-500">
                    Match score: {opp.eligibility.match_score}/100
                  </span>
                )}
              </div>
              <p className="mt-2 text-sm text-slate-700">{opp.eligibility?.summary}</p>
              <div className="mt-3 space-y-2">
                {opp.eligibility?.reasons.map((r, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2.5 rounded-xl bg-white px-3 py-2 text-xs border border-slate-200/80"
                  >
                    {r.passed === true ? (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 mt-0.5" />
                    ) : r.passed === false ? (
                      <XCircle className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
                    ) : (
                      <HelpCircle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
                    )}
                    <div>
                      <span className="font-semibold text-slate-800">{r.rule}: </span>
                      <span className="text-slate-600">{r.detail}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Structured Attributes */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="text-xs font-semibold uppercase text-slate-400">Type & Compensation</p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {formatOpportunityType(opp.opportunity_type)} · {opp.salary_or_stipend || 'Not specified'}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="text-xs font-semibold uppercase text-slate-400">Application Deadline</p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {formatDateTime(opp.application_deadline)}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="text-xs font-semibold uppercase text-slate-400">Branches & Batches</p>
                <p className="mt-1 text-sm text-slate-800">
                  {opp.eligible_branches.length ? opp.eligible_branches.join(', ') : 'Not specified'} ·{' '}
                  {opp.eligible_batches.length ? `Batch ${opp.eligible_batches.join(', ')}` : 'Batch unspecified'}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <p className="text-xs font-semibold uppercase text-slate-400">CGPA & Backlogs</p>
                <p className="mt-1 text-sm text-slate-800">
                  Min CGPA: {opp.min_cgpa ?? 'Not specified'} ·{' '}
                  {opp.backlog_requirement_text ||
                    (opp.max_active_backlogs !== null
                      ? `Max ${opp.max_active_backlogs} active backlogs`
                      : 'Backlog policy unspecified')}
                </p>
              </div>
            </div>

            {opp.job_description && (
              <div>
                <h3 className="text-sm font-bold text-slate-900">Extracted Job Summary</h3>
                <p className="mt-1.5 whitespace-pre-line rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-sm text-slate-700">
                  {opp.job_description}
                </p>
              </div>
            )}

            {/* Custom Reminder */}
            <form
              onSubmit={handleCreateCustomReminder}
              className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <BellPlus className="h-4 w-4 text-indigo-600" /> Schedule Custom Reminder
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <input
                  type="datetime-local"
                  value={reminderAt}
                  onChange={(e) => setReminderAt(e.target.value)}
                  required
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
                />
                <input
                  type="text"
                  value={reminderNote}
                  onChange={(e) => setReminderNote(e.target.value)}
                  placeholder="Optional note (e.g., Revise resume)"
                  className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
                >
                  Add Reminder
                </button>
              </div>
            </form>

            {/* Sources */}
            {opp.sources.length > 0 && (
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  Collected Sources ({opp.sources.length})
                </h3>
                <div className="mt-2 space-y-2">
                  {opp.sources.map((src) => (
                    <div key={src.id} className="rounded-xl border border-slate-200 p-3 text-xs">
                      <div className="flex items-center justify-between text-slate-500">
                        <span className="font-semibold uppercase text-indigo-600">
                          {src.source_type} {src.source_label ? `· ${src.source_label}` : ''}
                        </span>
                        <span>{formatDateTime(src.created_at)}</span>
                      </div>
                      {src.raw_content ? (
                        <p className="mt-2 whitespace-pre-line text-slate-700 line-clamp-4">{src.raw_content}</p>
                      ) : (
                        <p className="mt-1 italic text-slate-400">
                          Private source text hidden to protect student message privacy.
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-end gap-3 border-t border-slate-200 pt-4">
              <button
                type="button"
                onClick={handleMarkApplied}
                className="rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 cursor-pointer"
              >
                {opp.application_status ? `Tracked: ${opp.application_status}` : 'Mark as Applied'}
              </button>
              {opp.application_link && (
                <a
                  href={opp.application_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Open Application Link <ExternalLink className="h-4 w-4" />
                </a>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
