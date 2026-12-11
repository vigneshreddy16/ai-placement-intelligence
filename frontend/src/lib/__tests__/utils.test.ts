import { describe, expect, it } from 'vitest';
import { normalizeApiBase } from '../api';
import {
  formatDateTime,
  formatOpportunityType,
  formatRelativeDeadline,
  getEligibilityColors,
} from '../utils';

describe('frontend utility helpers', () => {
  it('formats opportunity types accurately', () => {
    expect(formatOpportunityType('internship')).toBe('Internship');
    expect(formatOpportunityType('full_time')).toBe('Full-Time');
    expect(formatOpportunityType('internship_ppo')).toBe('Internship + PPO');
    expect(formatOpportunityType('unknown')).toBe('Unspecified');
  });

  it('returns distinct badge color classes for each eligibility status', () => {
    expect(getEligibilityColors('Eligible').text).toContain('emerald');
    expect(getEligibilityColors('Not Eligible').text).toContain('rose');
    expect(getEligibilityColors('Needs Verification').text).toContain('amber');
    expect(getEligibilityColors('Insufficient Information').text).toContain('sky');
    expect(getEligibilityColors('Deadline Passed').text).toContain('slate');
  });

  it('detects passed, unknown, critical, soon, and normal deadlines', () => {
    expect(formatRelativeDeadline(null).urgency).toBe('unknown');
    expect(formatRelativeDeadline('2020-01-01T00:00:00Z').urgency).toBe('passed');

    const inTenHours = new Date(Date.now() + 10 * 60 * 60 * 1000).toISOString();
    expect(formatRelativeDeadline(inTenHours).urgency).toBe('critical');

    const inThreeDays = new Date(Date.now() + 72 * 60 * 60 * 1000).toISOString();
    expect(formatRelativeDeadline(inThreeDays).urgency).toBe('soon');

    const inTenDays = new Date(Date.now() + 240 * 60 * 60 * 1000).toISOString();
    expect(formatRelativeDeadline(inTenDays).urgency).toBe('normal');
  });

  it('handles missing or invalid dates cleanly in formatDateTime', () => {
    expect(formatDateTime(null)).toBe('Not specified');
    expect(formatDateTime('not-a-date')).toBe('Invalid date');
    expect(formatDateTime('2026-12-20T12:00:00Z')).not.toBe('Invalid date');
  });

  it('normalizes VITE_API_BASE_URL for local, Vercel, and Render hostnames', () => {
    expect(normalizeApiBase(undefined)).toBe('/api');
    expect(normalizeApiBase('/api')).toBe('/api');
    expect(normalizeApiBase('ai-placement-intelligence-api.onrender.com')).toBe(
      'https://ai-placement-intelligence-api.onrender.com/api'
    );
    expect(normalizeApiBase('https://api.example.com/api/')).toBe('https://api.example.com/api');
  });
});
