import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { PlusCircle } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Application, VerificationStatus } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatINR } from "@/lib/utils";
import { Alert, Button, Card, CardContent, CardHeader, CardTitle, Skeleton } from "@/components/ui/primitives";
import { ApplicationStatusBadge, VerificationBadge } from "@/components/StatusBadges";

interface EmployerDashboardResponse {
  employer: {
    id: number;
    organization_name: string;
    verification_status: VerificationStatus;
    is_simulated: boolean;
  };
  kpis: {
    active_gigs: number;
    total_gigs: number;
    total_applicants: number;
    pending_reviews: number;
    escrow_held_inr: number;
  };
  recent_applicants: Application[];
}

export function EmployerDashboard() {
  const { session, actorHeaders } = useAuth();
  const empId = session?.profileId;

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["employer-dashboard", empId],
    queryFn: () =>
      apiRequest<EmployerDashboardResponse>(`/dashboard/employer/${empId}`, {}, actorHeaders),
    enabled: Boolean(empId),
  });

  if (isLoading) return <Skeleton className="h-72 w-full" />;
  if (isError || !data) {
    const detail = error instanceof Error ? error.message : "Unexpected error.";
    return (
      <Alert variant="destructive" className="flex flex-wrap items-center justify-between gap-3">
        <span>Failed to load employer dashboard: {detail}</span>
        <Button size="sm" variant="outline" onClick={() => refetch()}>
          Retry
        </Button>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">{data.employer.organization_name}</h1>
          <div className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
            <VerificationBadge status={data.employer.verification_status} />
            <span>Simulated Demo Employer</span>
          </div>
        </div>
        <Link to="/employer/gigs/new">
          <Button>
            <PlusCircle className="h-4 w-4" /> Post New Gig
          </Button>
        </Link>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Active Gigs</p>
            <p className="text-2xl font-bold text-foreground tabular-nums mt-1">
              {data.kpis.active_gigs}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Total Applicants</p>
            <p className="text-2xl font-bold text-red-600 dark:text-red-400 tabular-nums mt-1">
              {data.kpis.total_applicants}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Pending Reviews</p>
            <p className="text-2xl font-bold text-amber-700 tabular-nums mt-1">
              {data.kpis.pending_reviews}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Escrow Held (Sim)</p>
            <p className="text-2xl font-bold text-emerald-700 tabular-nums mt-1">
              {formatINR(data.kpis.escrow_held_inr)}
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent Applicants</CardTitle>
          <Link to="/employer/gigs" className="text-xs font-medium text-red-600 dark:text-red-400 hover:underline">
            Manage Gigs →
          </Link>
        </CardHeader>
        <CardContent>
          {data.recent_applicants.length === 0 ? (
            <p className="text-sm text-muted-foreground py-6 text-center">No applicants yet.</p>
          ) : (
            <div className="divide-y divide-border/70">
              {data.recent_applicants.map((a) => (
                <div key={a.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-foreground">
                      {a.student_name} → {a.gig_title}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Fit: {Math.round(a.match_score_snapshot)}/100 • {formatDate(a.applied_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <ApplicationStatusBadge status={a.status} />
                    <Link to={`/employer/gigs/${a.gig_id}/applicants`}>
                      <Button size="sm" variant="outline">
                        Review
                      </Button>
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
