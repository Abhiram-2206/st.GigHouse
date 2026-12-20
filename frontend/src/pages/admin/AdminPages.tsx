import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "@/api/client";
import type { AuditLog, Gig, VerificationStatus } from "@/api/types";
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
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { RiskBadge, VerificationBadge } from "@/components/StatusBadges";

type AdminGigRow = Gig & {
  report_count: number;
  open_report_count: number;
  reports: { id: number; reason: string; details: string | null; status: string }[];
};

export function AdminReviewsPage() {
  const { actorHeaders } = useAuth();
  const qc = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);

  const { data: rows, isLoading } = useQuery({
    queryKey: ["admin-reviews"],
    queryFn: () => apiRequest<AdminGigRow[]>("/admin/reviews", {}, actorHeaders),
  });

  const moderateGig = useMutation({
    mutationFn: ({ id, review_status }: { id: number; review_status: string }) =>
      apiRequest(
        `/admin/gigs/${id}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            review_status,
            note: `Admin review updated to ${review_status}`,
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setNotice("Listing review status updated & recorded in audit logs.");
      qc.invalidateQueries({ queryKey: ["admin-reviews"] });
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
      qc.invalidateQueries({ queryKey: ["gigs"] });
    },
  });

  const updateVerif = useMutation({
    mutationFn: ({ empId, status }: { empId: number; status: VerificationStatus }) =>
      apiRequest(
        `/employers/${empId}/verification`,
        {
          method: "PATCH",
          body: JSON.stringify({
            verification_status: status,
            verification_note: "Simulated verification updated by Admin demo.",
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setNotice("Simulated employer verification updated & logged.");
      qc.invalidateQueries({ queryKey: ["admin-reviews"] });
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
  });

  if (isLoading) return <Skeleton className="h-72 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Admin Listing Review</h1>
        <p className="text-sm text-muted-foreground">
          Review flagged listings, neutral fraud-risk indicators, and simulated employer
          verification states.
        </p>
      </div>

      {notice && <Alert variant="success">{notice}</Alert>}

      <div className="space-y-3">
        {(rows || []).map((g) => (
          <Card key={g.id} className={g.risk_level === "high" ? "border-red-200" : ""}>
            <CardContent className="p-4 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold text-foreground">{g.title}</h3>
                    <RiskBadge level={g.risk_level} />
                    <Badge variant={g.review_status === "flagged_hidden" ? "destructive" : "outline"}>
                      Review: {g.review_status}
                    </Badge>
                    {g.open_report_count > 0 && (
                      <Badge variant="warning">{g.open_report_count} open report(s)</Badge>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    {g.employer.organization_name} • {formatINR(g.budget_inr)} •{" "}
                    <VerificationBadge status={g.employer.verification_status} />
                  </p>
                </div>
                <Select
                  className="w-40 h-8 text-xs"
                  value={g.employer.verification_status}
                  onChange={(e) =>
                    updateVerif.mutate({
                      empId: g.employer_id,
                      status: e.target.value as VerificationStatus,
                    })
                  }
                >
                  <option value="unverified">Unverified</option>
                  <option value="pending_review">Pending Review</option>
                  <option value="demo_verified">Demo Verified</option>
                </Select>
              </div>

              <div className="space-y-1">
                {g.risk_indicators.map((ind, idx) => (
                  <p key={idx} className="text-xs text-foreground/85">
                    • {ind.message}
                  </p>
                ))}
              </div>

              <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => moderateGig.mutate({ id: g.id, review_status: "active" })}
                >
                  Keep Active
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => moderateGig.mutate({ id: g.id, review_status: "under_review" })}
                >
                  Under Review
                </Button>
                <Button
                  size="sm"
                  variant="destructive"
                  onClick={() => moderateGig.mutate({ id: g.id, review_status: "flagged_hidden" })}
                >
                  Hide Listing
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

interface TrustSummary {
  total_gigs: number;
  active_visible_gigs: number;
  risk_breakdown: { low: number; caution: number; high: number };
  open_reports: number;
  rule_frequencies: { rule: string; count: number }[];
}

interface AdminUserRow {
  id: number;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  email_verified: boolean;
  is_demo: boolean;
  last_login_at: string | null;
  created_at: string;
}

export function TrustAuditPage() {
  const { actorHeaders } = useAuth();
  const qc = useQueryClient();

  const { data: users } = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => apiRequest<AdminUserRow[]>("/admin/users"),
  });

  const toggleUser = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      apiRequest(`/admin/users/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ is_active }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
  });

  const { data: summary } = useQuery({
    queryKey: ["admin-trust-summary"],
    queryFn: () => apiRequest<TrustSummary>("/admin/trust-summary", {}, actorHeaders),
  });

  const { data: logs, isLoading } = useQuery({
    queryKey: ["admin-audit-logs"],
    queryFn: () => apiRequest<AuditLog[]>("/admin/audit-logs?limit=50", {}, actorHeaders),
  });

  if (isLoading) return <Skeleton className="h-72 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Trust Indicators & Audit Logs</h1>
        <p className="text-sm text-muted-foreground">
          Rule-based risk overview and immutable append-only audit trail for critical state changes.
        </p>
      </div>

      {summary && (
        <div className="grid sm:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-4">
              <p className="text-xs text-muted-foreground">Visible Active Gigs</p>
              <p className="text-2xl font-bold tabular-nums">{summary.active_visible_gigs}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="text-xs text-muted-foreground">Low Risk</p>
              <p className="text-2xl font-bold text-emerald-700 tabular-nums">
                {summary.risk_breakdown.low}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="text-xs text-muted-foreground">Caution / High</p>
              <p className="text-2xl font-bold text-amber-700 tabular-nums">
                {summary.risk_breakdown.caution + summary.risk_breakdown.high}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="text-xs text-muted-foreground">Open Reports</p>
              <p className="text-2xl font-bold text-red-700 tabular-nums">{summary.open_reports}</p>
            </CardContent>
          </Card>
        </div>
      )}

      {summary && summary.rule_frequencies.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Triggered Risk Indicator Rules</CardTitle>
          </CardHeader>
          <CardContent className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.rule_frequencies}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="rule" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#D97706" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>User Management</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="border-b border-border text-muted-foreground">
              <tr>
                <th className="py-2 text-left">User</th>
                <th className="py-2 text-left">Role</th>
                <th className="py-2 text-left">Verified</th>
                <th className="py-2 text-left">Status</th>
                <th className="py-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/70">
              {(users || []).map((u) => (
                <tr key={u.id}>
                  <td className="py-2 pr-3">
                    <p className="font-semibold text-foreground">{u.full_name}</p>
                    <p className="text-muted-foreground">{u.email}</p>
                  </td>
                  <td className="py-2 pr-3 capitalize">
                    <Badge variant="outline">{u.role}</Badge>
                  </td>
                  <td className="py-2 pr-3">
                    <Badge variant={u.email_verified ? "success" : "warning"}>
                      {u.email_verified ? "Verified" : "Unverified"}
                    </Badge>
                  </td>
                  <td className="py-2 pr-3">
                    <Badge variant={u.is_active ? "success" : "destructive"}>
                      {u.is_active ? "Active" : "Deactivated"}
                    </Badge>
                  </td>
                  <td className="py-2 text-right">
                    {u.role !== "admin" && (
                      <Button
                        size="sm"
                        variant={u.is_active ? "outline" : "success"}
                        onClick={() => toggleUser.mutate({ id: u.id, is_active: !u.is_active })}
                      >
                        {u.is_active ? "Deactivate" : "Reactivate"}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Immutable Audit Trail</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="border-b border-border text-muted-foreground">
              <tr>
                <th className="py-2 text-left">Timestamp</th>
                <th className="py-2 text-left">Actor</th>
                <th className="py-2 text-left">Entity</th>
                <th className="py-2 text-left">Action</th>
                <th className="py-2 text-left">Transition</th>
                <th className="py-2 text-left">Note</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/70">
              {(logs || []).map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-3 whitespace-nowrap text-muted-foreground">
                    {formatDate(log.created_at)}
                  </td>
                  <td className="py-2 pr-3 capitalize font-medium">{log.actor_role}</td>
                  <td className="py-2 pr-3">
                    {log.entity_type} #{log.entity_id}
                  </td>
                  <td className="py-2 pr-3 font-mono text-[11px]">{log.action}</td>
                  <td className="py-2 pr-3">
                    {log.previous_state || "—"} → <strong>{log.new_state}</strong>
                  </td>
                  <td className="py-2 text-muted-foreground">{log.note || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
