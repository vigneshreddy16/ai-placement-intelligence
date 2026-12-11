import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, GitMerge, Loader2, ShieldCheck, X } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/utils';
import type { AdminMetrics, Opportunity } from '../types';
import { StatCard } from '../components/common/StatCard';

export const AdminPage: React.FC<{ onDataChanged: () => void }> = ({ onDataChanged }) => {
  const [metrics, setMetrics] = useState<AdminMetrics | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [filterMode, setFilterMode] = useState<'all' | 'needs_review' | 'has_conflict' | 'archived'>('all');
  const [loading, setLoading] = useState(true);

  const [editing, setEditing] = useState<Opportunity | null>(null);
  const [editCompany, setEditCompany] = useState('');
  const [editRole, setEditRole] = useState('');
  const [editMinCgpa, setEditMinCgpa] = useState('');
  const [editBranches, setEditBranches] = useState('');
  const [editBatches, setEditBatches] = useState('');
  const [editLocation, setEditLocation] = useState('');
  const [editSalary, setEditSalary] = useState('');
  const [editLink, setEditLink] = useState('');
  const [editDeadline, setEditDeadline] = useState('');
  const [resolveConflict, setResolveConflict] = useState(false);

  const [mergePrimary, setMergePrimary] = useState('');
  const [mergeDup, setMergeDup] = useState('');
  const [adminMsg, setAdminMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [m, opps] = await Promise.all([
        api.getAdminMetrics(),
        api.listAdminOpportunities(filterMode),
      ]);
      setMetrics(m);
      setOpportunities(opps);
    } finally {
      setLoading(false);
    }
  }, [filterMode]);

  useEffect(() => {
    void load();
  }, [load]);

  const openEditor = (opp: Opportunity) => {
    setEditing(opp);
    setEditCompany(opp.company_name);
    setEditRole(opp.job_role);
    setEditMinCgpa(opp.min_cgpa !== null ? String(opp.min_cgpa) : '');
    setEditBranches(opp.eligible_branches.join(', '));
    setEditBatches(opp.eligible_batches.join(', '));
    setEditLocation(opp.location || '');
    setEditSalary(opp.salary_or_stipend || '');
    setEditLink(opp.application_link || '');
    setEditDeadline(opp.application_deadline ? opp.application_deadline.slice(0, 16) : '');
    setResolveConflict(opp.has_deadline_conflict);
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    const parsedBatches = editBatches
      .split(',')
      .map((b) => Number(b.trim()))
      .filter((n) => Number.isInteger(n) && n >= 2020 && n <= 2035);
    await api.patchAdminOpportunity(editing.id, {
      company_name: editCompany,
      job_role: editRole,
      min_cgpa: editMinCgpa ? Number(editMinCgpa) : null,
      eligible_branches: editBranches
        .split(',')
        .map((b) => b.trim())
        .filter(Boolean),
      eligible_batches: parsedBatches,
      location: editLocation.trim() || null,
      salary_or_stipend: editSalary.trim() || null,
      application_link: editLink.trim() || null,
      application_deadline: editDeadline ? new Date(editDeadline).toISOString() : null,
      is_verified: true,
      resolve_deadline_conflict: resolveConflict,
    });
    setEditing(null);
    setAdminMsg('Opportunity updated, verified, and re-evaluated for all students.');
    onDataChanged();
    await load();
  };

  const handleToggleArchive = async (opp: Opportunity) => {
    await api.patchAdminOpportunity(opp.id, { is_archived: filterMode !== 'archived' });
    setEditing(null);
    setAdminMsg(filterMode === 'archived' ? 'Opportunity restored.' : 'Opportunity archived.');
    onDataChanged();
    await load();
  };

  const handleMerge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mergePrimary || !mergeDup) return;
    await api.mergeAdminDuplicates(mergePrimary, mergeDup);
    setMergePrimary('');
    setMergeDup('');
    setAdminMsg('Merged duplicate opportunity into primary record.');
    onDataChanged();
    await load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Admin Intelligence Review</h1>
        <p className="mt-1 text-sm text-slate-500">
          Review uncertain AI extractions, resolve conflicting deadlines, and merge duplicate postings.
        </p>
      </div>

      {adminMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {adminMsg}
        </div>
      )}

      {metrics && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Active Opportunities"
            value={metrics.total_opportunities}
            sublabel={`${metrics.total_sources} collected sources`}
            icon={<ShieldCheck className="h-5 w-5" />}
            accent="indigo"
          />
          <StatCard
            label="Needs Review"
            value={metrics.pending_review_count}
            sublabel="Low confidence or uncertain fields"
            icon={<AlertTriangle className="h-5 w-5" />}
            accent="amber"
          />
          <StatCard
            label="Deadline Conflicts"
            value={metrics.deadline_conflicts_count}
            sublabel="Multi-source discrepancies"
            icon={<AlertTriangle className="h-5 w-5" />}
            accent="rose"
          />
          <StatCard
            label="Users & Reminders"
            value={metrics.total_users}
            sublabel={`${metrics.pending_reminders} pending reminders`}
            icon={<CheckCircle2 className="h-5 w-5" />}
            accent="emerald"
          />
        </div>
      )}

      {/* Merge Duplicates Utility */}
      <form
        onSubmit={handleMerge}
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3"
      >
        <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <GitMerge className="h-4 w-4 text-indigo-600" /> Merge Duplicate Opportunities
        </h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <select
            value={mergePrimary}
            onChange={(e) => setMergePrimary(e.target.value)}
            required
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
          >
            <option value="">Select Primary Opportunity...</option>
            {opportunities.map((o) => (
              <option key={o.id} value={o.id}>
                {o.company_name} — {o.job_role} ({o.id.slice(0, 6)})
              </option>
            ))}
          </select>
          <select
            value={mergeDup}
            onChange={(e) => setMergeDup(e.target.value)}
            required
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs"
          >
            <option value="">Select Duplicate to Archive...</option>
            {opportunities.map((o) => (
              <option key={o.id} value={o.id}>
                {o.company_name} — {o.job_role} ({o.id.slice(0, 6)})
              </option>
            ))}
          </select>
          <button
            type="submit"
            className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
          >
            Merge Sources &amp; Archive Duplicate
          </button>
        </div>
      </form>

      {/* Filter Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'all', label: 'All Active' },
          { id: 'needs_review', label: 'Needs Review' },
          { id: 'has_conflict', label: 'Deadline Conflicts' },
          { id: 'archived', label: 'Archived' },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setFilterMode(tab.id as typeof filterMode)}
            className={`rounded-xl border px-3.5 py-2 text-xs font-semibold cursor-pointer ${
              filterMode === tab.id
                ? 'border-indigo-600 bg-indigo-50 text-indigo-700'
                : 'border-slate-200 bg-white text-slate-600'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-500">
          <Loader2 className="mr-2 h-6 w-6 animate-spin text-indigo-600" /> Loading review queue...
        </div>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-xs">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3 font-semibold">Company &amp; Role</th>
                <th className="px-4 py-3 font-semibold">Extraction</th>
                <th className="px-4 py-3 font-semibold">Deadline</th>
                <th className="px-4 py-3 font-semibold">Flags</th>
                <th className="px-4 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {opportunities.map((opp) => (
                <tr key={opp.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <div className="font-bold text-slate-900">{opp.company_name}</div>
                    <div className="text-slate-600">{opp.job_role}</div>
                  </td>
                  <td className="px-4 py-3">
                    <span className="font-semibold">{opp.extraction_mode}</span> ·{' '}
                    {Math.round(opp.extraction_confidence * 100)}%
                    {opp.uncertain_fields.length > 0 && (
                      <div className="text-amber-700 mt-0.5">
                        Uncertain: {opp.uncertain_fields.join(', ')}
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{formatDateTime(opp.application_deadline)}</td>
                  <td className="px-4 py-3 space-x-1">
                    {opp.is_verified ? (
                      <span className="rounded-md bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                        Verified
                      </span>
                    ) : (
                      <span className="rounded-md bg-amber-50 px-2 py-0.5 font-semibold text-amber-800">
                        Unverified
                      </span>
                    )}
                    {opp.has_deadline_conflict && (
                      <span className="rounded-md bg-rose-50 px-2 py-0.5 font-semibold text-rose-700">
                        Conflict
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => openEditor(opp)}
                      className="rounded-lg bg-indigo-600 px-3 py-1.5 font-semibold text-white hover:bg-indigo-700 cursor-pointer"
                    >
                      Review / Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Edit Modal */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Verify &amp; Correct Extraction</h3>
              <button type="button" onClick={() => setEditing(null)} className="text-slate-400 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>
            {editing.sources.length > 0 && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2">
                <p className="text-xs font-bold text-slate-700">
                  Original Sources ({editing.sources.length})
                </p>
                <div className="max-h-36 overflow-y-auto space-y-2">
                  {editing.sources.map((src) => (
                    <div key={src.id} className="rounded-lg bg-white p-2 text-[11px] border border-slate-200">
                      <div className="flex justify-between font-semibold text-indigo-600">
                        <span>
                          {src.source_type} {src.source_label ? `· ${src.source_label}` : ''}
                        </span>
                        <span className="text-slate-400">
                          {src.detected_deadline ? formatDateTime(src.detected_deadline) : 'No deadline'}
                        </span>
                      </div>
                      {src.raw_content && (
                        <p className="mt-1 whitespace-pre-line text-slate-700">{src.raw_content}</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
            <form onSubmit={handleSaveEdit} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Company Name</label>
                <input
                  type="text"
                  required
                  value={editCompany}
                  onChange={(e) => setEditCompany(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Job Role</label>
                <input
                  type="text"
                  required
                  value={editRole}
                  onChange={(e) => setEditRole(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Min CGPA</label>
                  <input
                    type="number"
                    step="0.01"
                    value={editMinCgpa}
                    onChange={(e) => setEditMinCgpa(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Deadline</label>
                  <input
                    type="datetime-local"
                    value={editDeadline}
                    onChange={(e) => setEditDeadline(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Eligible Branches (comma-separated)
                </label>
                <input
                  type="text"
                  value={editBranches}
                  onChange={(e) => setEditBranches(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Eligible Batches (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={editBatches}
                    onChange={(e) => setEditBatches(e.target.value)}
                    placeholder="2026, 2027"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Location</label>
                  <input
                    type="text"
                    value={editLocation}
                    onChange={(e) => setEditLocation(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">CTC / Stipend</label>
                  <input
                    type="text"
                    value={editSalary}
                    onChange={(e) => setEditSalary(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Application Link</label>
                  <input
                    type="url"
                    value={editLink}
                    onChange={(e) => setEditLink(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              {editing.has_deadline_conflict && (
                <label className="flex items-center gap-2 text-xs font-semibold text-amber-800">
                  <input
                    type="checkbox"
                    checked={resolveConflict}
                    onChange={(e) => setResolveConflict(e.target.checked)}
                  />
                  Mark conflicting deadline as resolved with the selected deadline above
                </label>
              )}
              <div className="flex items-center justify-between gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => handleToggleArchive(editing)}
                  className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100 cursor-pointer"
                >
                  {filterMode === 'archived' ? 'Restore' : 'Archive'}
                </button>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setEditing(null)}
                    className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 cursor-pointer"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
                  >
                    Save &amp; Verify
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
