import React, { useState } from 'react';
import { Link2, Loader2, MessageSquareText, Sparkles, X } from 'lucide-react';
import { api, ApiError } from '../../lib/api';
import type { SubmissionResult } from '../../types';

interface SubmitNotificationModalProps {
  open: boolean;
  onClose: () => void;
  onSubmitted: (result: SubmissionResult) => void;
}

const SAMPLE_TEXT = `Company: Infosys Finacle
Role: Specialist Programmer (Full-Time)
Eligibility: CSE, IT, AI/ML - 2027 Batch only
Minimum CGPA: 7.5 with no active backlogs
CTC: 12 LPA
Location: Bengaluru / Pune
Skills: Java, Python, SQL, Data Structures
Deadline: 2026-12-25 23:59
Apply: https://careers.infosys.com/sp-2027`;

export const SubmitNotificationModal: React.FC<SubmitNotificationModalProps> = ({
  open,
  onClose,
  onSubmitted,
}) => {
  const [sourceType, setSourceType] = useState<'web_text' | 'linkedin' | 'whatsapp_forward' | 'web_url'>('web_text');
  const [rawText, setRawText] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [sourceLabel, setSourceLabel] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await api.submitOpportunity({
        source_type: sourceType,
        raw_text: rawText.trim() || undefined,
        source_url: sourceUrl.trim() || undefined,
        source_label: sourceLabel.trim() || undefined,
      });
      setRawText('');
      setSourceUrl('');
      setSourceLabel('');
      onSubmitted(res);
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to extract opportunity.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
      <div className="w-full max-w-2xl rounded-2xl bg-white shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Forward or Submit Placement Notice</h2>
              <p className="text-xs text-slate-500">
                Paste WhatsApp forwards, LinkedIn posts, or a public career URL for AI extraction & deduplication.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-6">
          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {[
              { id: 'web_text', label: 'Placement Text' },
              { id: 'whatsapp_forward', label: 'WhatsApp Forward' },
              { id: 'linkedin', label: 'LinkedIn Post' },
              { id: 'web_url', label: 'Public URL' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setSourceType(opt.id as typeof sourceType)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold transition-all cursor-pointer ${
                  sourceType === opt.id
                    ? 'border-indigo-600 bg-indigo-50 text-indigo-700'
                    : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Source Label (optional)
            </label>
            <input
              type="text"
              value={sourceLabel}
              onChange={(e) => setSourceLabel(e.target.value)}
              placeholder="e.g., CSE 2027 WhatsApp Group or LinkedIn Recruiter"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
              <Link2 className="h-3.5 w-3.5" /> Public Job / Application URL {sourceType === 'web_url' ? '(required)' : '(optional)'}
            </label>
            <input
              type="url"
              value={sourceUrl}
              onChange={(e) => setSourceUrl(e.target.value)}
              required={sourceType === 'web_url'}
              placeholder="https://company.com/careers/role"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                <MessageSquareText className="h-3.5 w-3.5" /> Recruitment Message / Job Text
              </label>
              <button
                type="button"
                onClick={() => setRawText(SAMPLE_TEXT)}
                className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 cursor-pointer"
              >
                Insert sample text
              </button>
            </div>
            <textarea
              rows={6}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              required={sourceType !== 'web_url'}
              placeholder="Paste the complete WhatsApp forward, email body, or LinkedIn job post here..."
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Extracting & Checking Eligibility...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" /> Extract & Save Opportunity
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
