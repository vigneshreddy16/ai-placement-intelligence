import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { OpportunityCard } from '../opportunities/OpportunityCard';
import { AuthProvider } from '../../context/AuthContext';
import { AuthPage } from '../../pages/AuthPage';
import type { Opportunity } from '../../types';

afterEach(() => {
  cleanup();
});

const mockOpportunity: Opportunity = {
  id: 'opp-1',
  company_name: 'Stripe India',
  job_role: 'Software Engineer',
  opportunity_type: 'full_time',
  job_description: 'Distributed systems backend role',
  eligible_branches: ['CSE', 'IT'],
  eligible_batches: [2027],
  min_cgpa: 7.5,
  max_active_backlogs: 0,
  backlog_requirement_text: 'No active backlogs',
  required_skills: ['Python', 'SQL'],
  location: 'Bengaluru',
  salary_or_stipend: '28 LPA',
  application_deadline: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
  application_link: 'https://stripe.com/jobs',
  extraction_confidence: 0.95,
  extraction_mode: 'claude',
  is_demo: false,
  uncertain_fields: [],
  extraction_notes: null,
  has_deadline_conflict: true,
  conflicting_deadlines: [],
  needs_admin_review: false,
  is_verified: true,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  eligibility: {
    status: 'Eligible',
    match_score: 95,
    summary: 'All stated eligibility criteria satisfied.',
    reasons: [],
  },
  is_saved: false,
  application_status: null,
  source_count: 2,
  sources: [],
};

describe('UI components', () => {
  it('renders OpportunityCard details, conflict badge, and triggers actions', () => {
    const onSelect = vi.fn();
    const onToggleSave = vi.fn();
    const onQuickApply = vi.fn();

    render(
      <OpportunityCard
        opportunity={mockOpportunity}
        onSelect={onSelect}
        onToggleSave={onToggleSave}
        onQuickApplyTrack={onQuickApply}
      />
    );

    expect(screen.getByText('Stripe India')).toBeTruthy();
    expect(screen.getByText('Software Engineer')).toBeTruthy();
    expect(screen.getByText('Eligible')).toBeTruthy();
    expect(screen.getByText('Deadline Conflict')).toBeTruthy();
    expect(screen.getByText('2 sources merged')).toBeTruthy();

    fireEvent.click(screen.getByText('Details'));
    expect(onSelect).toHaveBeenCalledWith(mockOpportunity);

    fireEvent.click(screen.getByText('Mark Applied'));
    expect(onQuickApply).toHaveBeenCalledWith(mockOpportunity);
  });

  it('fills demo student credentials on AuthPage login view', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <AuthPage mode="login" />
        </AuthProvider>
      </MemoryRouter>
    );

    const fillBtn = screen.getByText('Fill Demo Student');
    fireEvent.click(fillBtn);

    const emailInput = screen.getByPlaceholderText('you@college.edu') as HTMLInputElement;
    expect(emailInput.value).toBe('student@placementdemo.com');
  });
});
