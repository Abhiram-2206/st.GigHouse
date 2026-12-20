import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Application, Gig, StudentProfile } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatINR } from "@/lib/utils";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Skeleton,
} from "@/components/ui/primitives";
import { EarningMilestoneCard } from "@/components/EarningMilestoneCard";
import {
  ApplicationStatusBadge,
  MatchScoreBadge,
  RiskBadge,
  VerificationBadge,
} from "@/components/StatusBadges";

interface DashboardResponse {
  student: StudentProfile;
  completeness_pct: number;
  earnings: {
    paid_inr: number;
    pending_inr: number;
    escrow_held_inr: number;
    completed_gigs: number;
    earning_goal_inr: number;
    milestone_pct: number;
    milestone_reached: boolean;
  };
  recommended_gigs: Gig[];
  recent_applications: Application[];
}

export function StudentDashboard() {
  const { session } = useAuth();
  const studentId = session?.profileId;

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["student-dashboard", studentId],
    queryFn: () => apiRequest<DashboardResponse>(`/dashboard/student/${studentId}`),
    enabled: Boolean(studentId),
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-36 w-full" />
        <div className="grid md:grid-cols-3 gap-4">
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
        </div>
      </div>
    );
  }

  if (isError || !data) {
    const detail = error instanceof Error ? error.message : "Unexpected error.";
    return (
      <Alert variant="destructive" className="flex flex-wrap items-center justify-between gap-3">
        <span>Failed to load student dashboard: {detail}</span>
        <Button size="sm" variant="outline" onClick={() => refetch()}>
          Retry
        </Button>
      </Alert>
    );
  }

  const { student, earnings, completeness_pct, recommended_gigs, recent_applications } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">
            Welcome back, {student.full_name.split(" ")[0]}!
          </h1>
          <p className="text-sm text-muted-foreground">
            {student.academic_year} • {student.branch} • {student.availability_hours_per_week}{" "}
            hrs/week available
          </p>
        </div>
        <Link to="/student/passport">
          <Button variant="outline">
            Skill Passport ({completeness_pct}%) <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
      </div>

      {/* Dynamic ₹500 Earning Milestone Journey */}
      <EarningMilestoneCard
        paidInr={earnings.paid_inr}
        pendingInr={earnings.pending_inr}
        escrowHeldInr={earnings.escrow_held_inr}
        completedGigs={earnings.completed_gigs}
        showCta
      />

      {/* Recommended Gigs */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-foreground">Recommended For You</h2>
            <p className="text-xs text-muted-foreground">
              Ranked by configurable hybrid Match Fit (0–100, not hiring probability)
            </p>
          </div>
          <Link to="/student/gigs" className="text-xs font-medium text-red-600 dark:text-red-400 hover:underline">
            View all gigs →
          </Link>
        </div>

        <div className="grid md:grid-cols-3 gap-4">
          {recommended_gigs.map((gig) => (
            <Card key={gig.id} className="flex flex-col hover:border-red-500/50 transition-colors">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2 mb-1">
                  {gig.match && <MatchScoreBadge score={gig.match.overall_score} />}
                  <RiskBadge level={gig.risk_level} />
                </div>
                <CardTitle className="text-sm">{gig.title}</CardTitle>
                <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
                  <span>{gig.employer.organization_name}</span>
                  <VerificationBadge status={gig.employer.verification_status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-3 mt-auto">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-base text-foreground tabular-nums">
                    {formatINR(gig.budget_inr)}
                  </span>
                  <span className="text-muted-foreground">
                    {gig.duration_days}d • {gig.required_hours_per_week}h/wk
                  </span>
                </div>
                {gig.match && (
                  <div className="flex flex-wrap gap-1">
                    {gig.match.matched_skills.slice(0, 2).map((s) => (
                      <Badge key={s} variant="success">
                        <CheckCircle2 className="h-3 w-3" /> {s}
                      </Badge>
                    ))}
                    {gig.match.missing_skills.slice(0, 1).map((s) => (
                      <Badge key={s} variant="warning">
                        Missing: {s}
                      </Badge>
                    ))}
                  </div>
                )}
                <Link to={`/student/gigs/${gig.id}`} className="block">
                  <Button variant={gig.already_applied ? "outline" : "default"} className="w-full" size="sm">
                    {gig.already_applied ? "View Applied Gig" : "View Match Details"}
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Recent Applications */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent Applications</CardTitle>
          <Link
            to="/student/applications"
            className="text-xs font-medium text-red-600 dark:text-red-400 hover:underline"
          >
            Open Tracker →
          </Link>
        </CardHeader>
        <CardContent>
          {recent_applications.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">
              No applications yet. Explore beginner-friendly gigs to apply for your first ₹500!
            </p>
          ) : (
            <div className="divide-y divide-border/70">
              {recent_applications.map((a) => (
                <div key={a.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-foreground">{a.gig_title}</p>
                    <p className="text-xs text-muted-foreground">
                      {a.employer_name} • {formatINR(a.gig_budget_inr)} • Applied{" "}
                      {formatDate(a.applied_at)}
                    </p>
                  </div>
                  <ApplicationStatusBadge status={a.status} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
