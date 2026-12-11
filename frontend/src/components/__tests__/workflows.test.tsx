import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { SubmitNotificationModal } from '../opportunities/SubmitNotificationModal';
import { TrackerPage } from '../../pages/TrackerPage';
import { DeadlinesPage } from '../../pages/DeadlinesPage';
import { AdminPage } from '../../pages/AdminPage';
import { api } from '../../lib/api';
import type { Opportunity } from '../../types';

vi.mock('../../lib/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../lib/api')>();
  return {
    ...actual,
    api: {
      ...actual.api,
      submitOpportunity: vi.fn(),
      listApplications: vi.fn(),
      updateApplication: vi.fn(),
      deleteApplication: vi.fn(),
      listOpportunities: vi.fn(),
      listReminders: vi.fn(),
      dispatchDueReminders: vi.fn(),
      deleteReminder: vi.fn(),
      getAdminMetrics: vi.fn(),
      listAdminOpportunities: vi.fn(),
      patchAdminOpportunity: vi.fn(),
      mergeAdminDuplicates: vi.fn(),
    },
  };
});

const sampleOpp: Opportunity = {
  id: 'opp-100',
  company_name: 'Razorpay',
  job_role: 'Frontend Intern',
  opportunity_type: 'internship',
  job_description: 'React + TypeScript internship',
  eligible_branches: ['CSE', 'IT'],
  eligible_batches: [2027],
  min_cgpa: 7.0,
  max_active_backlogs: 0,
  backlog_requirement_text: 'No active backlogs',
  required_skills: ['React', 'TypeScript'],
  location: 'Bengaluru',
  salary_or_stipend: '65,000/month',
  application_deadline: new Date(Date.now() + 36 * 60 * 60 * 1000).toISOString(),
  application_link: 'https://razorpay.com/jobs',
  extraction_confidence: 0.88,
  extraction_mode: 'demo_fallback',
  is_demo: true,
  uncertain_fields: ['application_deadline'],
  extraction_notes: null,
  has_deadline_conflict: true,
  conflicting_deadlines: [{ deadline: new Date().toISOString(), source: 'WhatsApp Group' }],
  needs_admin_review: true,
  is_verified: false,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  eligibility: {
    status: 'Needs Verification',
    match_score: 82,
    summary: 'Conflicting deadlines reported across sources.',
    reasons: [],
  },
  is_saved: false,
  application_status: 'applied',
  source_count: 1,
  sources: [
    {
      id: 'src-1',
      source_type: 'whatsapp_forward',
      source_label: 'CSE WhatsApp Group',
      detected_deadline: new Date().toISOString(),
      created_at: new Date().toISOString(),
      raw_content: 'Razorpay hiring Frontend Interns for 2027 batch.',
    },
  ],
};

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  cleanup();
});

describe('Placement Intelligence workflow pages', () => {
  it('submits a WhatsApp forward through SubmitNotificationModal', async () => {
    const onSubmitted = vi.fn();
    const onClose = vi.fn();
    vi.mocked(api.submitOpportunity).mockResolvedValue({
      opportunity: sampleOpp,
      deduplicated: false,
      matched_existing_id: null,
      deadline_conflict_detected: false,
      extraction_mode: 'demo_fallback',
      message: 'Opportunity extracted, evaluated, and saved.',
    });

    render(<SubmitNotificationModal open={true} onClose={onClose} onSubmitted={onSubmitted} />);

    fireEvent.click(screen.getByText('WhatsApp Forward'));
    fireEvent.click(screen.getByText('Insert sample text'));
    fireEvent.click(screen.getByText('Extract & Save Opportunity'));

    await waitFor(() => {
      expect(api.submitOpportunity).toHaveBeenCalledWith(
        expect.objectContaining({
          source_type: 'whatsapp_forward',
        })
      );
    });
    expect(onSubmitted).toHaveBeenCalled();
    expect(onClose).toHaveBeenCalled();
  });

  it('loads and updates tracked applications in TrackerPage', async () => {
    vi.mocked(api.listApplications).mockResolvedValue([
      {
        id: 'app-1',
        user_id: 'u-1',
        opportunity_id: sampleOpp.id,
        status: 'applied',
        notes: 'Initial submit',
        applied_at: new Date().toISOString(),
        assessment_date: null,
        interview_date: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        opportunity: sampleOpp,
      },
    ]);
    vi.mocked(api.updateApplication).mockResolvedValue({
      id: 'app-1',
      user_id: 'u-1',
      opportunity_id: sampleOpp.id,
      status: 'assessment',
      notes: 'OA scheduled',
      applied_at: new Date().toISOString(),
      assessment_date: null,
      interview_date: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      opportunity: sampleOpp,
    });

    render(<TrackerPage refreshSignal={0} onSelectOpportunity={vi.fn()} />);

    await screen.findByText('Frontend Intern');
    const noteInput = screen.getByPlaceholderText(/Add OA link/i);
    fireEvent.change(noteInput, { target: { value: 'OA scheduled' } });
    fireEvent.click(screen.getByText('Save Details'));

    await waitFor(() => {
      expect(api.updateApplication).toHaveBeenCalledWith(
        'app-1',
        expect.objectContaining({ notes: 'OA scheduled' })
      );
    });
  });

  it('renders DeadlinesPage and triggers manual due reminder sweep', async () => {
    vi.mocked(api.listOpportunities).mockResolvedValue([sampleOpp]);
    vi.mocked(api.listReminders).mockResolvedValue([
      {
        id: 'rem-1',
        opportunity_id: sampleOpp.id,
        company_name: 'Razorpay',
        job_role: 'Frontend Intern',
        application_deadline: sampleOpp.application_deadline,
        reminder_type: '48h',
        trigger_at: new Date().toISOString(),
        status: 'pending',
        custom_note: null,
        sent_at: null,
      },
    ]);
    vi.mocked(api.dispatchDueReminders).mockResolvedValue({ dispatched: 1 });

    render(<DeadlinesPage refreshSignal={0} onSelectOpportunity={vi.fn()} />);

    await screen.findByText('Razorpay — Frontend Intern');
    fireEvent.click(screen.getByText('Run Due Reminder Sweep'));

    await screen.findByText(/Processed 1 due reminder/);
  });

  it('opens AdminPage Review / Edit modal with sources and saves verification', async () => {
    vi.mocked(api.getAdminMetrics).mockResolvedValue({
      total_users: 4,
      total_opportunities: 5,
      total_sources: 6,
      pending_review_count: 2,
      deadline_conflicts_count: 1,
      demo_opportunities_count: 5,
      total_applications: 1,
      pending_reminders: 3,
    });
    vi.mocked(api.listAdminOpportunities).mockResolvedValue([sampleOpp]);
    vi.mocked(api.patchAdminOpportunity).mockResolvedValue({ ...sampleOpp, is_verified: true });

    render(<AdminPage onDataChanged={vi.fn()} />);

    await screen.findByText('Razorpay');
    fireEvent.click(screen.getByText('Review / Edit'));

    await screen.findByText('Original Sources (1)');
    expect(screen.getByText(/Razorpay hiring Frontend Interns/)).toBeTruthy();

    fireEvent.click(screen.getByText('Save & Verify'));
    await waitFor(() => {
      expect(api.patchAdminOpportunity).toHaveBeenCalledWith(
        sampleOpp.id,
        expect.objectContaining({
          is_verified: true,
          resolve_deadline_conflict: true,
        })
      );
    });
  });
});
