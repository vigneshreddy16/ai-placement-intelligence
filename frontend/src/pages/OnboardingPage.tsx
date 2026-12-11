import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { GraduationCap, Loader2, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ApiError } from '../lib/api';

const BRANCH_OPTIONS = ['CSE', 'IT', 'AI/ML', 'ECE', 'EEE', 'ME', 'CE', 'CHEM'];

export const OnboardingPage: React.FC = () => {
  const { profile, saveProfile, user } = useAuth();
  const navigate = useNavigate();

  const [college, setCollege] = useState(profile?.college || '');
  const [branch, setBranch] = useState(profile?.branch || 'CSE');
  const [cgpa, setCgpa] = useState(profile?.cgpa !== null && profile?.cgpa !== undefined ? String(profile.cgpa) : '8.0');
  const [gradYear, setGradYear] = useState(String(profile?.graduation_year || 2027));
  const [activeBacklogs, setActiveBacklogs] = useState(String(profile?.active_backlogs ?? 0));
  const [backlogHistory, setBacklogHistory] = useState(String(profile?.backlog_history ?? 0));
  const [skillsText, setSkillsText] = useState((profile?.skills || ['Python', 'SQL', 'React']).join(', '));
  const [rolesText, setRolesText] = useState(
    (profile?.preferred_roles || ['Software Engineer', 'Backend Intern']).join(', ')
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await saveProfile({
        college: college.trim() || null,
        branch: branch.trim() || null,
        cgpa: cgpa ? Number(cgpa) : null,
        graduation_year: gradYear ? Number(gradYear) : null,
        active_backlogs: Number(activeBacklogs) || 0,
        backlog_history: Number(backlogHistory) || 0,
        skills: skillsText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_roles: rolesText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_locations: ['Bengaluru', 'Remote'],
        notify_web: true,
        notify_telegram: true,
        notify_email: true,
        remind_48h: true,
        remind_6h: true,
        complete_onboarding: true,
      });
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-12">
      <div className="mx-auto max-w-2xl rounded-3xl border border-slate-200 bg-white p-8 shadow-lg">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-600 text-white">
            <GraduationCap className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Complete Your Placement Profile, {user?.full_name}
            </h1>
            <p className="text-sm text-slate-500">
              Our deterministic eligibility engine uses these details to evaluate every incoming job alert.
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">College / University</label>
              <input
                type="text"
                required
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                placeholder="e.g., NIT Trichy / VIT Vellore"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Branch / Department</label>
              <select
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm"
              >
                {BRANCH_OPTIONS.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Graduation Year (Batch)</label>
              <input
                type="number"
                required
                min={2024}
                max={2032}
                value={gradYear}
                onChange={(e) => setGradYear(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Current CGPA (out of 10)</label>
              <input
                type="number"
                step="0.01"
                min={0}
                max={10}
                required
                value={cgpa}
                onChange={(e) => setCgpa(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Active Backlogs</label>
                <input
                  type="number"
                  min={0}
                  max={30}
                  value={activeBacklogs}
                  onChange={(e) => setActiveBacklogs(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">History Backlogs</label>
                <input
                  type="number"
                  min={0}
                  max={30}
                  value={backlogHistory}
                  onChange={(e) => setBacklogHistory(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                />
              </div>
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Skills (comma-separated)
              </label>
              <input
                type="text"
                value={skillsText}
                onChange={(e) => setSkillsText(e.target.value)}
                placeholder="Python, TypeScript, React, SQL, Docker"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Preferred Roles (comma-separated)
              </label>
              <input
                type="text"
                value={rolesText}
                onChange={(e) => setRolesText(e.target.value)}
                placeholder="Software Engineer, Backend Intern, Data Analyst"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Save Profile &amp; Evaluate Opportunities
          </button>
        </form>
      </div>
    </div>
  );
};
