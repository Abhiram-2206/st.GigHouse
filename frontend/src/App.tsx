import React, { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { AppShell } from "@/components/layout/AppShell";
import { LandingPage } from "@/pages/LandingPage";
import {
  AccessDeniedPage,
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from "@/pages/auth/AuthPages";
import type { Role } from "@/api/types";
import { Skeleton } from "@/components/ui/primitives";

// Route-level code splitting keeps the initial landing/login bundle fast and lean.
const StudentDashboard = lazy(() =>
  import("@/pages/student/StudentDashboard").then((m) => ({ default: m.StudentDashboard }))
);
const SkillPassportPage = lazy(() =>
  import("@/pages/student/SkillPassportPage").then((m) => ({ default: m.SkillPassportPage }))
);
const FindGigsPage = lazy(() =>
  import("@/pages/student/FindGigsPage").then((m) => ({ default: m.FindGigsPage }))
);
const GigDetailPage = lazy(() =>
  import("@/pages/student/GigDetailPage").then((m) => ({ default: m.GigDetailPage }))
);
const SkillProofsPage = lazy(() =>
  import("@/pages/student/SkillProofsPage").then((m) => ({ default: m.SkillProofsPage }))
);
const ApplicationsPage = lazy(() =>
  import("@/pages/student/ApplicationsPage").then((m) => ({ default: m.ApplicationsPage }))
);
const EarningsPage = lazy(() =>
  import("@/pages/student/EarningsPage").then((m) => ({ default: m.EarningsPage }))
);
const EmployerDashboard = lazy(() =>
  import("@/pages/employer/EmployerDashboard").then((m) => ({ default: m.EmployerDashboard }))
);
const ApplicantsPage = lazy(() =>
  import("@/pages/employer/EmployerGigsPages").then((m) => ({ default: m.ApplicantsPage }))
);
const CreateGigPage = lazy(() =>
  import("@/pages/employer/EmployerGigsPages").then((m) => ({ default: m.CreateGigPage }))
);
const ManageGigsPage = lazy(() =>
  import("@/pages/employer/EmployerGigsPages").then((m) => ({ default: m.ManageGigsPage }))
);
const WorkPaymentsPage = lazy(() =>
  import("@/pages/employer/WorkPaymentsPage").then((m) => ({ default: m.WorkPaymentsPage }))
);
const AdminReviewsPage = lazy(() =>
  import("@/pages/admin/AdminPages").then((m) => ({ default: m.AdminReviewsPage }))
);
const TrustAuditPage = lazy(() =>
  import("@/pages/admin/AdminPages").then((m) => ({ default: m.TrustAuditPage }))
);
const AdminMediatorPage = lazy(() =>
  import("@/pages/mediator/MediatorPages").then((m) => ({ default: m.AdminMediatorPage }))
);
const EmployerProfilePage = lazy(() =>
  import("@/pages/mediator/MediatorPages").then((m) => ({ default: m.EmployerProfilePage }))
);
const MessagingInbox = lazy(() =>
  import("@/pages/mediator/MediatorPages").then((m) => ({ default: m.MessagingInbox }))
);
const NotificationsPage = lazy(() =>
  import("@/pages/mediator/MediatorPages").then((m) => ({ default: m.NotificationsPage }))
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      refetchOnWindowFocus: false,
    },
  },
});

function RouteFallback() {
  return (
    <div className="p-6 max-w-5xl mx-auto space-y-4">
      <Skeleton className="h-10 w-64" />
      <Skeleton className="h-44 w-full" />
    </div>
  );
}

function ProtectedRoute({
  allowed,
  children,
}: {
  allowed: Role[];
  children: React.ReactNode;
}) {
  const { session, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen bg-background p-8">
        <Skeleton className="h-40 w-full max-w-4xl mx-auto" />
      </div>
    );
  }
  if (!session) return <Navigate to="/login" replace />;
  if (!allowed.includes(session.role)) return <Navigate to="/access-denied" replace />;
  return (
    <AppShell>
      <Suspense fallback={<RouteFallback />}>{children}</Suspense>
    </AppShell>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Screens */}
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
              <Route path="/access-denied" element={<AccessDeniedPage />} />

              {/* Student Routes (Strictly Student Role) */}
              <Route
                path="/student/dashboard"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <StudentDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/passport"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <SkillPassportPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/gigs"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <FindGigsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/gigs/:gigId"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <GigDetailPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/skill-proofs"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <SkillProofsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/applications"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <ApplicationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/student/earnings"
                element={
                  <ProtectedRoute allowed={["student"]}>
                    <EarningsPage />
                  </ProtectedRoute>
                }
              />

              {/* Employer Routes (Strictly Employer Role) */}
              <Route
                path="/employer/dashboard"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <EmployerDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/employer/gigs/new"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <CreateGigPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/employer/gigs"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <ManageGigsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/employer/gigs/:gigId/applicants"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <ApplicantsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/employer/work-payments"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <WorkPaymentsPage />
                  </ProtectedRoute>
                }
              />

              {/* Admin Routes (Strictly Admin Role) */}
              <Route
                path="/admin/mediator"
                element={
                  <ProtectedRoute allowed={["admin"]}>
                    <AdminMediatorPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/reviews"
                element={
                  <ProtectedRoute allowed={["admin"]}>
                    <AdminReviewsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/trust"
                element={
                  <ProtectedRoute allowed={["admin"]}>
                    <TrustAuditPage />
                  </ProtectedRoute>
                }
              />

              {/* Employer Profile & Admin Inbox */}
              <Route
                path="/employer/profile"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <EmployerProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/employer/messages"
                element={
                  <ProtectedRoute allowed={["employer"]}>
                    <MessagingInbox />
                  </ProtectedRoute>
                }
              />

              {/* Shared Authenticated Notifications */}
              <Route
                path="/notifications"
                element={
                  <ProtectedRoute allowed={["student", "employer", "admin"]}>
                    <NotificationsPage />
                  </ProtectedRoute>
                }
              />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

export default App;
