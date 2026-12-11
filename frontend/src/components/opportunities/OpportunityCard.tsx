import React from 'react';
import {
  AlertTriangle,
  Bookmark,
  BookmarkCheck,
  Building2,
  CheckCircle2,
  Clock,
  ExternalLink,
  Layers,
  MapPin,
  Sparkles,
} from 'lucide-react';
import { formatDateTime, formatOpportunityType, formatRelativeDeadline } from '../../lib/utils';
import type { Opportunity } from '../../types';
import { EligibilityBadge } from './EligibilityBadge';

interface OpportunityCardProps {
  opportunity: Opportunity;
  onSelect: (opp: Opportunity) => void;
  onToggleSave: (opp: Opportunity) => void;
  onQuickApplyTrack: (opp: Opportunity) => void;
}

export const OpportunityCard: React.FC<OpportunityCardProps> = ({
  opportunity,
  onSelect,
  onToggleSave,
  onQuickApplyTrack,
}) => {
  const deadlineInfo = formatRelativeDeadline(opportunity.application_deadline);
  const urgencyBadgeClass =
    deadlineInfo.urgency === 'critical'
      ? 'bg-rose-50 text-rose-700 border-rose-200'
      : deadlineInfo.urgency === 'soon'
      ? 'bg-amber-50 text-amber-800 border-amber-200'
      : deadlineInfo.urgency === 'passed'
      ? 'bg-slate-100 text-slate-500 border-slate-200'
      : 'bg-slate-50 text-slate-600 border-slate-200';

  return (
    <div className="group flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xs transition-all hover:border-indigo-300 hover:shadow-md">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-600">
                <Building2 className="h-3.5 w-3.5" />
                {opportunity.company_name}
              </span>
              {opportunity.is_demo && (
                <span className="rounded-md bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700 ring-1 ring-violet-200">
                  Demo Data
                </span>
              )}
              {opportunity.is_verified && (
                <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700">
                  <CheckCircle2 className="h-3 w-3" /> Verified
                </span>
              )}
              {opportunity.has_deadline_conflict && (
                <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800 ring-1 ring-amber-200">
                  <AlertTriangle className="h-3 w-3" /> Deadline Conflict
                </span>
              )}
            </div>

            <button
              type="button"
              onClick={() => onSelect(opportunity)}
              className="mt-1.5 block text-left text-lg font-bold text-slate-900 group-hover:text-indigo-600 transition-colors cursor-pointer"
            >
              {opportunity.job_role}
            </button>
          </div>

          <button
            type="button"
            onClick={() => onToggleSave(opportunity)}
            title={opportunity.is_saved ? 'Remove from saved' : 'Save opportunity'}
            className={`rounded-xl p-2 transition-colors cursor-pointer ${
              opportunity.is_saved
                ? 'bg-indigo-50 text-indigo-600 hover:bg-indigo-100'
                : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700'
            }`}
          >
            {opportunity.is_saved ? <BookmarkCheck className="h-5 w-5" /> : <Bookmark className="h-5 w-5" />}
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <EligibilityBadge status={opportunity.eligibility?.status} />
          <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${urgencyBadgeClass}`}>
            <Clock className="h-3 w-3" />
            {deadlineInfo.label}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
            {formatOpportunityType(opportunity.opportunity_type)}
          </span>
          {opportunity.source_count > 1 && (
            <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
              <Layers className="h-3 w-3" /> {opportunity.source_count} sources merged
            </span>
          )}
        </div>

        {opportunity.eligibility?.summary && (
          <p className="mt-3 text-xs leading-relaxed text-slate-600 bg-slate-50 rounded-xl px-3 py-2 border border-slate-100">
            {opportunity.eligibility.summary}
          </p>
        )}

        <div className="mt-3.5 grid grid-cols-2 gap-2 text-xs text-slate-600">
          <div className="flex items-center gap-1.5 truncate">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            <span className="truncate">{opportunity.location || 'Location not specified'}</span>
          </div>
          <div className="flex items-center gap-1.5 truncate">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            <span className="truncate">{opportunity.salary_or_stipend || 'Comp not specified'}</span>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {opportunity.min_cgpa !== null && (
            <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
              Min CGPA: {opportunity.min_cgpa}
            </span>
          )}
          {opportunity.eligible_branches.slice(0, 3).map((b) => (
            <span key={b} className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
              {b}
            </span>
          ))}
          {opportunity.eligible_batches.map((batch) => (
            <span key={batch} className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
              Batch {batch}
            </span>
          ))}
        </div>
      </div>

      <div className="mt-5 flex items-center justify-between gap-2 border-t border-slate-100 pt-3.5">
        <span className="text-[11px] text-slate-500 truncate">
          {opportunity.application_deadline
            ? `Due ${formatDateTime(opportunity.application_deadline)}`
            : 'No deadline parsed'}
        </span>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => onSelect(opportunity)}
            className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            Details
          </button>

          {opportunity.application_status ? (
            <span className="rounded-lg bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 capitalize">
              {opportunity.application_status}
            </span>
          ) : (
            <button
              type="button"
              onClick={() => onQuickApplyTrack(opportunity)}
              className="rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
            >
              Mark Applied
            </button>
          )}

          {opportunity.application_link && (
            <a
              href={opportunity.application_link}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              Apply <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      </div>
    </div>
  );
};
