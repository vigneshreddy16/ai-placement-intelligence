import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Bot, CheckCircle2, Loader2, Mail, RefreshCw, Save, Send } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, ApiError } from '../lib/api';
import type { IntegrationStatus } from '../types';

export const SettingsPage: React.FC<{ onDataChanged: () => void }> = ({ onDataChanged }) => {
  const { profile, saveProfile } = useAuth();

  const [college, setCollege] = useState(profile?.college || '');
  const [branch, setBranch] = useState(profile?.branch || '');
  const [cgpa, setCgpa] = useState(profile?.cgpa !== null && profile?.cgpa !== undefined ? String(profile.cgpa) : '');
  const [gradYear, setGradYear] = useState(profile?.graduation_year ? String(profile.graduation_year) : '');
  const [activeBacklogs, setActiveBacklogs] = useState(String(profile?.active_backlogs ?? 0));
  const [backlogHistory, setBacklogHistory] = useState(String(profile?.backlog_history ?? 0));
  const [skillsText, setSkillsText] = useState((profile?.skills || []).join(', '));
  const [rolesText, setRolesText] = useState((profile?.preferred_roles || []).join(', '));
  const [notifyWeb, setNotifyWeb] = useState(profile?.notify_web ?? true);
  const [notifyTelegram, setNotifyTelegram] = useState(profile?.notify_telegram ?? true);
  const [notifyEmail, setNotifyEmail] = useState(profile?.notify_email ?? true);
  const [remind48h, setRemind48h] = useState(profile?.remind_48h ?? true);
  const [remind6h, setRemind6h] = useState(profile?.remind_6h ?? true);

  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);
  const [simForwardText, setSimForwardText] = useState('');
  const [simGmailText, setSimGmailText] = useState('');
  const [integMsg, setIntegMsg] = useState<string | null>(null);
  const [integErr, setIntegErr] = useState<string | null>(null);
  const [searchParams, setSearchParams] = useSearchParams();

  const loadIntegrations = useCallback(async () => {
    try {
      const data = await api.listIntegrations();
      setIntegrations(data);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    void loadIntegrations();
  }, [loadIntegrations]);

  useEffect(() => {
    if (searchParams.get('gmail') === 'connected') {
      setIntegMsg('Gmail account connected successfully! Click Sync Now to import placement emails.');
      setSearchParams({}, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileMsg(null);
    try {
      await saveProfile({
        college: college.trim() || null,
        branch: branch.trim() || null,
        cgpa: cgpa ? Number(cgpa) : null,
        graduation_year: gradYear ? Number(gradYear) : null,
        active_backlogs: Number(activeBacklogs) || 0,
        backlog_history: Number(backlogHistory) || 0,
        skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_roles: rolesText.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_locations: profile?.preferred_locations || [],
        notify_web: notifyWeb,
        notify_telegram: notifyTelegram,
        notify_email: notifyEmail,
        remind_48h: remind48h,
        remind_6h: remind6h,
        complete_onboarding: true,
      });
      setProfileMsg('Profile & preferences saved. All opportunities re-evaluated!');
      onDataChanged();
    } finally {
      setSavingProfile(false);
    }
  };

  const telegram = integrations.find((i) => i.provider === 'telegram');
  const gmail = integrations.find((i) => i.provider === 'gmail');

  const handleGenerateTgCode = async () => {
    setIntegErr(null);
    const updated = await api.createTelegramLinkCode();
    setIntegrations((prev) => prev.map((p) => (p.provider === 'telegram' ? updated : p)));
    setIntegMsg(`Send "/start ${updated.link_code}" to the Telegram bot to link your account.`);
  };

  const handleSimForward = async (e: React.FormEvent) => {
    e.preventDefault();
    setIntegErr(null);
    setIntegMsg(null);
    try {
      const res = await api.simulateTelegramForward({
        text: simForwardText,
        forwarded_from: 'WhatsApp Placement Forward (Simulated)',
      });
      setSimForwardText('');
      setIntegMsg(`${res.message} (${res.opportunity.company_name} — ${res.opportunity.eligibility?.status})`);
      onDataChanged();
    } catch (err) {
      setIntegErr(err instanceof ApiError ? err.message : 'Simulation failed.');
    }
  };

  const handleConnectGmail = async () => {
    setIntegErr(null);
    try {
      const { auth_url } = await api.connectGmail();
      window.location.href = auth_url;
    } catch (err) {
      setIntegErr(err instanceof ApiError ? err.message : 'Could not initiate Gmail OAuth.');
    }
  };

  const handleSyncGmail = async () => {
    setIntegErr(null);
    try {
      const res = await api.syncGmail();
      setIntegMsg(`Synced ${res.synced} placement email(s) from Gmail.`);
      onDataChanged();
    } catch (err) {
      setIntegErr(err instanceof ApiError ? err.message : 'Gmail sync failed.');
    }
  };

  const handleSimGmailSync = async (e: React.FormEvent) => {
    e.preventDefault();
    setIntegErr(null);
    setIntegMsg(null);
    try {
      const res = await api.simulateGmailSync({
        text: simGmailText,
        forwarded_from: 'Demo Gmail Placement Email',
      });
      setSimGmailText('');
      setIntegMsg(`${res.message} (${res.opportunity.company_name} — ${res.opportunity.eligibility?.status})`);
      onDataChanged();
    } catch (err) {
      setIntegErr(err instanceof ApiError ? err.message : 'Simulated Gmail sync failed.');
    }
  };

  return (
    <div className="space-y-8 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Integrations &amp; Profile Settings</h1>
        <p className="mt-1 text-sm text-slate-500">
          Connect Telegram &amp; Gmail for Forward-and-Forget ingestion, and manage your academic eligibility profile.
        </p>
      </div>

      {/* Integrations */}
      {integMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {integMsg}
        </div>
      )}
      {integErr && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {integErr}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Telegram Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
                <Bot className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Telegram Bot</h2>
                <p className="text-xs text-slate-500">Forward WhatsApp &amp; Telegram placement alerts</p>
              </div>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                telegram?.is_connected ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
              }`}
            >
              {telegram?.is_connected ? `Linked (${telegram.external_username})` : 'Not Linked'}
            </span>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleGenerateTgCode}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
            >
              {telegram?.link_code ? 'Regenerate Link Code' : 'Generate Link Code'}
            </button>
            {telegram?.is_connected && (
              <button
                type="button"
                onClick={async () => {
                  await api.disconnectTelegram();
                  await loadIntegrations();
                }}
                className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                Disconnect
              </button>
            )}
          </div>

          {telegram?.link_code && (
            <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-900">
              Send <code className="font-bold">/start {telegram.link_code}</code> to{' '}
              <strong>{telegram.bot_username ? `@${telegram.bot_username}` : 'your configured Telegram Bot'}</strong>.
            </div>
          )}

          <form onSubmit={handleSimForward} className="border-t border-slate-100 pt-4 space-y-2">
            <p className="text-xs font-semibold text-slate-700">Test Forwarded Message Ingestion</p>
            <textarea
              rows={3}
              required
              value={simForwardText}
              onChange={(e) => setSimForwardText(e.target.value)}
              placeholder="Paste a WhatsApp/Telegram forward here to test the Telegram ingestion pipeline..."
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
            >
              <Send className="h-3.5 w-3.5" /> Simulate Telegram Forward
            </button>
          </form>
        </div>

        {/* Gmail OAuth Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
                <Mail className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">Gmail OAuth</h2>
                <p className="text-xs text-slate-500">Encrypted read-only placement email sync</p>
              </div>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                gmail?.is_connected ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
              }`}
            >
              {gmail?.is_connected ? `Connected (${gmail.external_username})` : 'Disconnected'}
            </span>
          </div>

          <p className="text-xs leading-relaxed text-slate-600">
            OAuth access and refresh tokens are encrypted at rest with Fernet symmetric encryption before database
            storage. Only placement/recruitment emails matching placement keywords are scanned.
          </p>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleConnectGmail}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 cursor-pointer"
            >
              {gmail?.is_connected ? 'Reconnect Gmail OAuth' : 'Connect Gmail via OAuth'}
            </button>
            {gmail?.is_connected && (
              <>
                <button
                  type="button"
                  onClick={handleSyncGmail}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Sync Now
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    await api.disconnectGmail();
                    await loadIntegrations();
                  }}
                  className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 cursor-pointer"
                >
                  Disconnect
                </button>
              </>
            )}
          </div>

          {!gmail?.configured_on_server && (
            <p className="rounded-xl bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-800">
              Server note: Set <code>GOOGLE_CLIENT_ID</code> and <code>GOOGLE_CLIENT_SECRET</code> in <code>.env</code>{' '}
              to enable live Google OAuth consent flow.
            </p>
          )}

          <form onSubmit={handleSimGmailSync} className="border-t border-slate-100 pt-4 space-y-2">
            <p className="text-xs font-semibold text-slate-700">Test Placement Email Ingestion</p>
            <textarea
              rows={3}
              required
              value={simGmailText}
              onChange={(e) => setSimGmailText(e.target.value)}
              placeholder="Paste a placement email subject & body to test Gmail extraction without OAuth..."
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
            >
              <Mail className="h-3.5 w-3.5" /> Simulate Gmail Ingestion
            </button>
          </form>
        </div>
      </div>

      {/* Editable Student Profile */}
      <form onSubmit={handleSaveProfile} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">Academic Profile &amp; Reminder Preferences</h2>
          {profileMsg && (
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" /> {profileMsg}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">College</label>
            <input
              type="text"
              value={college}
              onChange={(e) => setCollege(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Branch</label>
            <input
              type="text"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">CGPA</label>
            <input
              type="number"
              step="0.01"
              min={0}
              max={10}
              value={cgpa}
              onChange={(e) => setCgpa(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Graduation Year</label>
            <input
              type="number"
              value={gradYear}
              onChange={(e) => setGradYear(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Active Backlogs</label>
            <input
              type="number"
              min={0}
              value={activeBacklogs}
              onChange={(e) => setActiveBacklogs(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Backlog History</label>
            <input
              type="number"
              min={0}
              value={backlogHistory}
              onChange={(e) => setBacklogHistory(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Skills (comma-separated)</label>
            <input
              type="text"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred Roles (comma-separated)</label>
            <input
              type="text"
              value={rolesText}
              onChange={(e) => setRolesText(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-5">
          {[
            { label: 'Web Alerts', checked: notifyWeb, set: setNotifyWeb },
            { label: 'Telegram Alerts', checked: notifyTelegram, set: setNotifyTelegram },
            { label: 'Email Alerts', checked: notifyEmail, set: setNotifyEmail },
            { label: '48h Reminder', checked: remind48h, set: setRemind48h },
            { label: '6h Reminder', checked: remind6h, set: setRemind6h },
          ].map((pref) => (
            <label key={pref.label} className="flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={pref.checked}
                onChange={(e) => pref.set(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              />
              {pref.label}
            </label>
          ))}
        </div>

        <button
          type="submit"
          disabled={savingProfile}
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
        >
          {savingProfile ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          Save &amp; Re-Evaluate Eligibility
        </button>
      </form>
    </div>
  );
};
