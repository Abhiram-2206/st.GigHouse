import React from "react";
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
import { StudentDashboard } from "@/pages/student/StudentDashboard";
import { SkillPassportPage } from "@/pages/student/SkillPassportPage";
import { FindGigsPage } from "@/pages/student/FindGigsPage";
import { GigDetailPage } from "@/pages/student/GigDetailPage";
import { SkillProofsPage } from "@/pages/student/SkillProofsPage";
import { ApplicationsPage } from "@/pages/student/ApplicationsPage";
import { EarningsPage } from "@/pages/student/EarningsPage";
import { EmployerDashboard } from "@/pages/employer/EmployerDashboard";
import {
  ApplicantsPage,
  CreateGigPage,
  ManageGigsPage,
} from "@/pages/employer/EmployerGigsPages";
import { WorkPaymentsPage } from "@/pages/employer/WorkPaymentsPage";
import { AdminReviewsPage, TrustAuditPage } from "@/pages/admin/AdminPages";
import {
  AdminMediatorPage,
  EmployerProfilePage,
  MessagingInbox,
  NotificationsPage,
} from "@/pages/mediator/MediatorPages";
import type { Role } from "@/api/types";
import { Skeleton } from "@/components/ui/primitives";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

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
  return <AppShell>{children}</AppShell>;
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
