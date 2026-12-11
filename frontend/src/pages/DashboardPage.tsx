import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bookmark,
  Briefcase,
  CheckCircle2,
  Clock,
  Loader2,
  Plus,
  Send,
  TrendingUp,
} from 'lucide-react';
import { api } from '../lib/api';
import type { DashboardStats, Opportunity } from '../types';
import { StatCard } from '../components/common/StatCard';
import { OpportunityCard } from '../components/opportunities/OpportunityCard';

interface DashboardPageProps {
  refreshSignal: number;
  onSelectOpportunity: (opp: Opportunity) => void;
  onOpenSubmitModal: () => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  refreshSignal,
  onSelectOpportunity,
  onOpenSubmitModal,
}) => {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [s, opps] = await Promise.all([
        api.getDashboardStats(),
        api.listOpportunities({ sort_by: 'nearest_deadline' }),
      ]);
      setStats(s);
      setOpportunities(opps);
    } finally {
      setLoading(false);
    }
  }, []);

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

  if (loading && !stats) {
    return (
      <div className="flex items-center justify-center py-24 text-slate-500">
        <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading placement dashboard...
      </div>
    );
  }

  const maxElig = Math.max(1, ...(Object.values(stats?.eligibility_breakdown || { a: 1 })));
  const maxApp = Math.max(1, ...(Object.values(stats?.application_breakdown || { a: 1 })));
  const topOpportunities = opportunities.slice(0, 6);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Placement Intelligence Overview</h1>
          <p className="mt-1 text-sm text-slate-500">
            Real-time eligibility analysis, deduplicated openings, and upcoming deadline alerts.
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenSubmitModal}
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-indigo-700 cursor-pointer"
        >
          <Plus className="h-4 w-4" /> Forward / Submit Opportunity
        </button>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          label="Total Opportunities"
          value={stats?.total_opportunities ?? 0}
          sublabel="Deduplicated active listings"
          icon={<Briefcase className="h-5 w-5" />}
          accent="indigo"
          onClick={() => navigate('/opportunities')}
        />
        <StatCard
          label="Eligible For You"
          value={stats?.eligible_opportunities ?? 0}
          sublabel={`${stats?.needs_verification_count ?? 0} need verification`}
          icon={<CheckCircle2 className="h-5 w-5" />}
          accent="emerald"
          onClick={() => navigate('/eligible')}
        />
        <StatCard
          label="Deadlines (48h)"
          value={stats?.upcoming_deadlines_48h ?? 0}
          sublabel={`${stats?.upcoming_deadlines_7d ?? 0} within 7 days`}
          icon={<Clock className="h-5 w-5" />}
          accent="rose"
          onClick={() => navigate('/deadlines')}
        />
        <StatCard
          label="Saved Roles"
          value={stats?.saved_opportunities ?? 0}
          sublabel="Bookmarked to apply"
          icon={<Bookmark className="h-5 w-5" />}
          accent="amber"
          onClick={() => navigate('/saved')}
        />
        <StatCard
          label="Applications"
          value={stats?.total_applications ?? 0}
          sublabel="Tracked across stages"
          icon={<Send className="h-5 w-5" />}
          accent="sky"
          onClick={() => navigate('/tracker')}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-indigo-600" /> Eligibility Breakdown
            </h2>
            <span className="text-xs text-slate-400">Python rule engine</span>
          </div>
          <div className="space-y-3">
            {Object.entries(stats?.eligibility_breakdown || {}).map(([label, count]) => {
              const pct = Math.round((count / maxElig) * 100);
              const barColor =
                label === 'Eligible'
                  ? 'bg-emerald-500'
                  : label === 'Not Eligible'
                  ? 'bg-rose-500'
                  : label === 'Needs Verification'
                  ? 'bg-amber-500'
                  : label === 'Insufficient Information'
                  ? 'bg-sky-500'
                  : 'bg-slate-400';
              return (
                <div key={label}>
                  <div className="flex justify-between text-xs font-medium text-slate-700 mb-1">
                    <span>{label}</span>
                    <span className="font-bold">{count}</span>
                  </div>
                  <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-slate-900">Application Funnel</h2>
            <button
              type="button"
              onClick={() => navigate('/tracker')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 cursor-pointer"
            >
              Open Tracker →
            </button>
          </div>
          <div className="space-y-3">
            {Object.entries(stats?.application_breakdown || {}).map(([stage, count]) => {
              const pct = Math.round((count / maxApp) * 100);
              const color =
                stage === 'selected'
                  ? 'bg-emerald-500'
                  : stage === 'rejected'
                  ? 'bg-rose-400'
                  : stage === 'interview'
                  ? 'bg-violet-500'
                  : stage === 'assessment'
                  ? 'bg-amber-500'
                  : 'bg-indigo-500';
              return (
                <div key={stage}>
                  <div className="flex justify-between text-xs font-medium text-slate-700 mb-1 capitalize">
                    <span>{stage}</span>
                    <span className="font-bold">{count}</span>
                  </div>
                  <div className="h-2.5 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Priority Deadlines Feed */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-slate-900">Sorted by Nearest Deadline</h2>
          <button
            type="button"
            onClick={() => navigate('/opportunities')}
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 cursor-pointer"
          >
            View all opportunities →
          </button>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {topOpportunities.map((opp) => (
            <OpportunityCard
              key={opp.id}
              opportunity={opp}
              onSelect={onSelectOpportunity}
              onToggleSave={handleToggleSave}
              onQuickApplyTrack={handleQuickApply}
            />
          ))}
        </div>
      </div>
    </div>
  );
};
