import React, { useCallback, useEffect, useState } from 'react';
import { Briefcase, Filter, Loader2, Search } from 'lucide-react';
import { api } from '../lib/api';
import type { Opportunity } from '../types';
import { EmptyState } from '../components/common/EmptyState';
import { OpportunityCard } from '../components/opportunities/OpportunityCard';

interface OpportunitiesPageProps {
  mode: 'all' | 'eligible' | 'saved';
  refreshSignal: number;
  onSelectOpportunity: (opp: Opportunity) => void;
  onOpenSubmitModal: () => void;
}

export const OpportunitiesPage: React.FC<OpportunitiesPageProps> = ({
  mode,
  refreshSignal,
  onSelectOpportunity,
  onOpenSubmitModal,
}) => {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [eligibilityFilter, setEligibilityFilter] = useState(mode === 'eligible' ? 'Eligible' : '');
  const [typeFilter, setTypeFilter] = useState('');
  const [sortBy, setSortBy] = useState<'nearest_deadline' | 'newest' | 'match_score'>('nearest_deadline');

  useEffect(() => {
    setEligibilityFilter(mode === 'eligible' ? 'Eligible' : '');
  }, [mode]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listOpportunities({
        search: search || undefined,
        eligibility_status: mode === 'eligible' ? 'Eligible' : eligibilityFilter || undefined,
        opportunity_type: typeFilter || undefined,
        saved_only: mode === 'saved',
        sort_by: sortBy,
      });
      setOpportunities(data);
    } finally {
      setLoading(false);
    }
  }, [search, eligibilityFilter, typeFilter, sortBy, mode]);

  useEffect(() => {
    void loadData();
  }, [loadData, refreshSignal]);

  const handleToggleSave = async (opp: Opportunity) => {
    if (opp.is_saved) {
      await api.unsaveOpportunity(opp.id);
    } else {
      await api.saveOpportunity(opp.id);
    }
    await loadData();
  };

  const handleQuickApply = async (opp: Opportunity) => {
    await api.upsertApplication({ opportunity_id: opp.id, status: 'applied' });
    await loadData();
  };

  const title =
    mode === 'eligible'
      ? 'Eligible Opportunities'
      : mode === 'saved'
      ? 'Saved Opportunities'
      : 'All Opportunities';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {mode === 'eligible'
              ? 'Filtered to opportunities where you satisfy branch, batch, CGPA, and backlog requirements.'
              : mode === 'saved'
              ? 'Bookmarked roles you plan to apply for.'
              : 'All deduplicated opportunities collected across Telegram, Gmail, LinkedIn, and web submissions.'}
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenSubmitModal}
          className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 cursor-pointer"
        >
          + Submit Opportunity
        </button>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search company, role, skill..."
            className="w-full rounded-xl border border-slate-200 pl-9 pr-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        {mode !== 'eligible' && (
          <select
            value={eligibilityFilter}
            onChange={(e) => setEligibilityFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
          >
            <option value="">All Eligibility Statuses</option>
            <option value="Eligible">Eligible</option>
            <option value="Needs Verification">Needs Verification</option>
            <option value="Insufficient Information">Insufficient Information</option>
            <option value="Not Eligible">Not Eligible</option>
            <option value="Deadline Passed">Deadline Passed</option>
          </select>
        )}

        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
        >
          <option value="">All Job Types</option>
          <option value="internship">Internship</option>
          <option value="internship_ppo">Internship + PPO</option>
          <option value="full_time">Full-Time</option>
        </select>

        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-slate-400 shrink-0" />
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
          >
            <option value="nearest_deadline">Sort: Nearest Deadline</option>
            <option value="match_score">Sort: Highest Match Score</option>
            <option value="newest">Sort: Recently Added</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading opportunities...
        </div>
      ) : opportunities.length === 0 ? (
        <EmptyState
          icon={<Briefcase className="h-6 w-6" />}
          title="No matching opportunities"
          description="Try clearing filters or submit a placement announcement to extract and evaluate it."
          action={
            <button
              type="button"
              onClick={onOpenSubmitModal}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 cursor-pointer"
            >
              Submit Placement Notice
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {opportunities.map((opp) => (
            <OpportunityCard
              key={opp.id}
              opportunity={opp}
              onSelect={onSelectOpportunity}
              onToggleSave={handleToggleSave}
              onQuickApplyTrack={handleQuickApply}
            />
          ))}
        </div>
      )}
    </div>
  );
};
