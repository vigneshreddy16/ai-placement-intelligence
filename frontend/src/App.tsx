import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { AppShell } from './components/layout/AppShell';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { OpportunityDetailModal } from './components/opportunities/OpportunityDetailModal';
import { SubmitNotificationModal } from './components/opportunities/SubmitNotificationModal';
import { AdminPage } from './pages/AdminPage';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { DeadlinesPage } from './pages/DeadlinesPage';
import { LandingPage } from './pages/LandingPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { OpportunitiesPage } from './pages/OpportunitiesPage';
import { SettingsPage } from './pages/SettingsPage';
import { TrackerPage } from './pages/TrackerPage';
import type { Opportunity, SubmissionResult } from './types';

const WorkspaceRoutes: React.FC = () => {
  const [submitModalOpen, setSubmitModalOpen] = useState(false);
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [banner, setBanner] = useState<string | null>(null);

  const triggerRefresh = () => setRefreshSignal((prev) => prev + 1);

  const handleSubmitted = (res: SubmissionResult) => {
    setBanner(`${res.message} (${res.opportunity.company_name} — ${res.opportunity.eligibility?.status})`);
    triggerRefresh();
    setTimeout(() => setBanner(null), 7000);
  };

  return (
    <AppShell onOpenSubmitModal={() => setSubmitModalOpen(true)}>
      {banner && (
        <div className="mb-6 flex items-center justify-between rounded-2xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-sm font-medium text-indigo-900">
          <span>{banner}</span>
          <button
            type="button"
            onClick={() => setBanner(null)}
            className="text-xs font-bold text-indigo-700 hover:underline cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      <Routes>
        <Route
          path="/dashboard"
          element={
            <DashboardPage
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp: Opportunity) => setSelectedOpportunityId(opp.id)}
              onOpenSubmitModal={() => setSubmitModalOpen(true)}
            />
          }
        />
        <Route
          path="/opportunities"
          element={
            <OpportunitiesPage
              mode="all"
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp) => setSelectedOpportunityId(opp.id)}
              onOpenSubmitModal={() => setSubmitModalOpen(true)}
            />
          }
        />
        <Route
          path="/eligible"
          element={
            <OpportunitiesPage
              mode="eligible"
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp) => setSelectedOpportunityId(opp.id)}
              onOpenSubmitModal={() => setSubmitModalOpen(true)}
            />
          }
        />
        <Route
          path="/saved"
          element={
            <OpportunitiesPage
              mode="saved"
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp) => setSelectedOpportunityId(opp.id)}
              onOpenSubmitModal={() => setSubmitModalOpen(true)}
            />
          }
        />
        <Route
          path="/tracker"
          element={
            <TrackerPage
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp) => setSelectedOpportunityId(opp.id)}
            />
          }
        />
        <Route
          path="/deadlines"
          element={
            <DeadlinesPage
              refreshSignal={refreshSignal}
              onSelectOpportunity={(opp) => setSelectedOpportunityId(opp.id)}
            />
          }
        />
        <Route path="/notifications" element={<NotificationsPage refreshSignal={refreshSignal} />} />
        <Route path="/settings" element={<SettingsPage onDataChanged={triggerRefresh} />} />
        <Route
          path="/admin"
          element={
            <ProtectedRoute requireAdmin>
              <AdminPage onDataChanged={triggerRefresh} />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>

      <SubmitNotificationModal
        open={submitModalOpen}
        onClose={() => setSubmitModalOpen(false)}
        onSubmitted={handleSubmitted}
      />
      <OpportunityDetailModal
        opportunityId={selectedOpportunityId}
        onClose={() => setSelectedOpportunityId(null)}
        onUpdated={triggerRefresh}
      />
    </AppShell>
  );
};

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route
            path="/onboarding"
            element={
              <ProtectedRoute skipOnboardingCheck>
                <OnboardingPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <WorkspaceRoutes />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
