export type UserRole = 'student' | 'admin';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  onboarding_completed: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  college: string | null;
  branch: string | null;
  cgpa: number | null;
  graduation_year: number | null;
  active_backlogs: number;
  backlog_history: number;
  skills: string[];
  preferred_roles: string[];
  preferred_locations: string[];
  notify_web: boolean;
  notify_telegram: boolean;
  notify_email: boolean;
  remind_48h: boolean;
  remind_6h: boolean;
  updated_at: string;
}

export interface StudentProfileUpdate {
  college?: string | null;
  branch?: string | null;
  cgpa?: number | null;
  graduation_year?: number | null;
  active_backlogs: number;
  backlog_history: number;
  skills: string[];
  preferred_roles: string[];
  preferred_locations: string[];
  notify_web: boolean;
  notify_telegram: boolean;
  notify_email: boolean;
  remind_48h: boolean;
  remind_6h: boolean;
  complete_onboarding: boolean;
}

export type EligibilityStatus =
  | 'Eligible'
  | 'Not Eligible'
  | 'Needs Verification'
  | 'Insufficient Information'
  | 'Deadline Passed';

export interface EligibilityReason {
  rule: string;
  passed: boolean | null;
  detail: string;
}

export interface EligibilityInfo {
  status: EligibilityStatus;
  match_score: number;
  summary: string;
  reasons: EligibilityReason[];
  evaluated_at?: string | null;
}

export interface SourceSummary {
  id: string;
  source_type: string;
  source_label: string | null;
  detected_deadline: string | null;
  created_at: string;
  raw_content?: string | null;
}

export interface ConflictingDeadline {
  deadline: string;
  source: string;
}

export interface Opportunity {
  id: string;
  company_name: string;
  job_role: string;
  opportunity_type: 'internship' | 'full_time' | 'internship_ppo' | 'unknown' | string;
  job_description: string | null;
  eligible_branches: string[];
  eligible_batches: number[];
  min_cgpa: number | null;
  max_active_backlogs: number | null;
  backlog_requirement_text: string | null;
  required_skills: string[];
  location: string | null;
  salary_or_stipend: string | null;
  application_deadline: string | null;
  application_link: string | null;
  extraction_confidence: number;
  extraction_mode: string;
  is_demo: boolean;
  uncertain_fields: string[];
  extraction_notes: string | null;
  has_deadline_conflict: boolean;
  conflicting_deadlines: ConflictingDeadline[];
  needs_admin_review: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  eligibility: EligibilityInfo | null;
  is_saved: boolean;
  application_status: ApplicationStatus | null;
  source_count: number;
  sources: SourceSummary[];
}

export interface SubmissionResult {
  opportunity: Opportunity;
  deduplicated: boolean;
  matched_existing_id: string | null;
  deadline_conflict_detected: boolean;
  extraction_mode: string;
  message: string;
}

export type ApplicationStatus = 'applied' | 'assessment' | 'interview' | 'selected' | 'rejected';

export interface ApplicationRecord {
  id: string;
  user_id: string;
  opportunity_id: string;
  status: ApplicationStatus;
  notes: string | null;
  applied_at: string | null;
  assessment_date: string | null;
  interview_date: string | null;
  created_at: string;
  updated_at: string;
  opportunity: Opportunity | null;
}

export interface DashboardStats {
  total_opportunities: number;
  eligible_opportunities: number;
  needs_verification_count: number;
  upcoming_deadlines_48h: number;
  upcoming_deadlines_7d: number;
  saved_opportunities: number;
  total_applications: number;
  application_breakdown: Record<string, number>;
  eligibility_breakdown: Record<string, number>;
}

export interface Reminder {
  id: string;
  opportunity_id: string;
  company_name: string | null;
  job_role: string | null;
  application_deadline: string | null;
  reminder_type: '48h' | '6h' | 'custom' | string;
  trigger_at: string;
  status: 'pending' | 'sent' | 'cancelled' | 'skipped' | string;
  custom_note: string | null;
  sent_at: string | null;
}

export interface NotificationItem {
  id: string;
  opportunity_id: string | null;
  title: string;
  message: string;
  channel: 'web' | 'telegram' | 'email' | string;
  category: string;
  is_read: boolean;
  delivery_status: string;
  created_at: string;
}

export interface IntegrationStatus {
  provider: 'telegram' | 'gmail';
  is_connected: boolean;
  external_id: string | null;
  external_username: string | null;
  link_code: string | null;
  link_code_expires_at: string | null;
  last_synced_at: string | null;
  configured_on_server: boolean;
  bot_username: string | null;
  metadata_json: Record<string, unknown>;
}

export interface AdminMetrics {
  total_users: number;
  total_opportunities: number;
  total_sources: number;
  pending_review_count: number;
  deadline_conflicts_count: number;
  demo_opportunities_count: number;
  total_applications: number;
  pending_reminders: number;
}
