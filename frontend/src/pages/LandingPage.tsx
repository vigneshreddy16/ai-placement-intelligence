import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BellRing,
  Bot,
  CheckCircle2,
  GitMerge,
  Mail,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      {/* Header */}
      <header className="border-b border-white/10 bg-slate-950/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-base font-extrabold tracking-tight">AI Placement Intelligence</span>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-500 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-400"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-300 hover:text-white"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-500 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-400"
                >
                  Get Started <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden px-4 pt-20 pb-24 sm:px-6 lg:px-8">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-96 bg-gradient-to-b from-indigo-600/20 via-transparent to-transparent" />
        <div className="relative mx-auto max-w-5xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/10 px-4 py-1.5 text-xs font-semibold text-indigo-300">
            <Bot className="h-3.5 w-3.5" /> Forward-and-Forget Placement Copilot
          </span>
          <h1 className="mt-6 text-4xl font-extrabold tracking-tight sm:text-6xl">
            Never Miss a Placement Deadline{' '}
            <span className="bg-gradient-to-r from-indigo-400 to-cyan-300 bg-clip-text text-transparent">
              Ever Again
            </span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Forward recruitment messages from WhatsApp or Telegram, sync Gmail placement alerts, or paste LinkedIn
            job posts. AI extracts every detail, Python rules check your exact eligibility, duplicates are merged,
            and automated 48h &amp; 6h reminders keep you ahead.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 rounded-2xl bg-indigo-500 px-7 py-3.5 text-sm font-bold text-white shadow-lg shadow-indigo-500/25 hover:bg-indigo-400"
            >
              Create Student Account <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 rounded-2xl border border-white/15 bg-white/5 px-7 py-3.5 text-sm font-bold text-white hover:bg-white/10"
            >
              Sign in / Try Demo
            </Link>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 pb-24 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: Bot,
              title: 'Telegram Forward-and-Forget',
              desc: 'Forward chaotic WhatsApp & Telegram placement alerts directly to your linked bot. Zero manual copy-pasting.',
            },
            {
              icon: Mail,
              title: 'Gmail OAuth Placement Sync',
              desc: 'Securely connect Gmail with encrypted OAuth tokens to pull campus & off-campus recruitment announcements.',
            },
            {
              icon: Sparkles,
              title: 'Claude AI Structured Extraction',
              desc: 'Extracts company, role, CGPA cutoff, branches, batches, CTC, deadline, and flags uncertain fields without hallucinating.',
            },
            {
              icon: CheckCircle2,
              title: 'Deterministic Eligibility Rules',
              desc: 'Pure Python rule engine compares your CGPA, branch, batch, and backlogs with transparent pass/fail explanations.',
            },
            {
              icon: GitMerge,
              title: 'Smart Deduplication & Conflict Flags',
              desc: 'Merges repeated posts across WhatsApp, Gmail, and LinkedIn while flagging conflicting deadlines for review.',
            },
            {
              icon: BellRing,
              title: '48h, 6h & Custom Reminders',
              desc: 'Celery & Redis workers dispatch timely alerts across Web, Telegram, and Email without duplicate spam.',
            },
          ].map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-white/10 bg-white/5 p-6 backdrop-blur-xs"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-500/20 text-indigo-300">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold text-white">{feat.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{feat.desc}</p>
              </div>
            );
          })}
        </div>

        <div className="mt-12 flex items-center justify-center gap-2 text-xs text-slate-400">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          Privacy-first collection: no unauthorized WhatsApp scraping or private LinkedIn scraping.
        </div>
      </section>
    </div>
  );
};
