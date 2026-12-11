import type { EligibilityStatus } from '../types';

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return 'Not specified';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return 'Invalid date';
  return dt.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatRelativeDeadline(iso: string | null | undefined): {
  label: string;
  urgency: 'critical' | 'soon' | 'normal' | 'passed' | 'unknown';
} {
  if (!iso) {
    return { label: 'Deadline not specified', urgency: 'unknown' };
  }
  const target = new Date(iso).getTime();
  if (Number.isNaN(target)) {
    return { label: 'Invalid deadline', urgency: 'unknown' };
  }
  const diffMs = target - Date.now();
  if (diffMs <= 0) {
    return { label: 'Deadline passed', urgency: 'passed' };
  }
  const hours = Math.floor(diffMs / (1000 * 60 * 60));
  const mins = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));
  if (hours < 6) {
    return { label: `${hours}h ${mins}m left`, urgency: 'critical' };
  }
  if (hours < 48) {
    return { label: `${hours}h left`, urgency: 'critical' };
  }
  const days = Math.floor(hours / 24);
  if (days <= 5) {
    return { label: `${days}d ${hours % 24}h left`, urgency: 'soon' };
  }
  return { label: `${days} days left`, urgency: 'normal' };
}

export function getEligibilityColors(status: EligibilityStatus | string | undefined): {
  bg: string;
  text: string;
  border: string;
  dot: string;
} {
  switch (status) {
    case 'Eligible':
      return {
        bg: 'bg-emerald-50',
        text: 'text-emerald-700',
        border: 'border-emerald-200',
        dot: 'bg-emerald-500',
      };
    case 'Not Eligible':
      return {
        bg: 'bg-rose-50',
        text: 'text-rose-700',
        border: 'border-rose-200',
        dot: 'bg-rose-500',
      };
    case 'Needs Verification':
      return {
        bg: 'bg-amber-50',
        text: 'text-amber-800',
        border: 'border-amber-200',
        dot: 'bg-amber-500',
      };
    case 'Insufficient Information':
      return {
        bg: 'bg-sky-50',
        text: 'text-sky-700',
        border: 'border-sky-200',
        dot: 'bg-sky-500',
      };
    case 'Deadline Passed':
      return {
        bg: 'bg-slate-100',
        text: 'text-slate-600',
        border: 'border-slate-200',
        dot: 'bg-slate-400',
      };
    default:
      return {
        bg: 'bg-slate-50',
        text: 'text-slate-600',
        border: 'border-slate-200',
        dot: 'bg-slate-400',
      };
  }
}

export function formatOpportunityType(type: string): string {
  switch (type) {
    case 'internship':
      return 'Internship';
    case 'full_time':
      return 'Full-Time';
    case 'internship_ppo':
      return 'Internship + PPO';
    default:
      return 'Unspecified';
  }
}
