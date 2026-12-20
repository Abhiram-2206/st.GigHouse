import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "@/api/client";
import type { EarningsResponse } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatINR } from "@/lib/utils";
import {
  Alert,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Skeleton,
} from "@/components/ui/primitives";
import { EscrowStatusBadge, PaymentStatusBadge } from "@/components/StatusBadges";
import { EarningMilestoneCard } from "@/components/EarningMilestoneCard";

export function EarningsPage() {
  const { session, actorHeaders } = useAuth();
  const studentId = session?.profileId;

  const { data, isLoading } = useQuery({
    queryKey: ["student-earnings", studentId],
    queryFn: () =>
      apiRequest<EarningsResponse>(`/students/${studentId}/earnings`, {}, actorHeaders),
    enabled: Boolean(studentId),
  });

  if (isLoading || !data) return <Skeleton className="h-80 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Earnings Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Transparent overview of completed gigs, simulated escrow protection, and payment status.
        </p>
      </div>

      <Alert variant="warning">
        <strong>Simulated Escrow & Payment Status:</strong> {data.disclaimer}
      </Alert>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Paid (Simulated)</p>
            <p className="text-2xl font-bold text-emerald-700 tabular-nums mt-1">
              {formatINR(data.paid_inr)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Pending Payment</p>
            <p className="text-2xl font-bold text-amber-700 tabular-nums mt-1">
              {formatINR(data.pending_inr)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Escrow Held (Sim)</p>
            <p className="text-2xl font-bold text-red-600 dark:text-red-400 tabular-nums mt-1">
              {formatINR(data.escrow_held_inr)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-muted-foreground">Completed Gigs</p>
            <p className="text-2xl font-bold text-foreground tabular-nums mt-1">
              {data.completed_gigs}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Dynamic ₹500 Milestone Bar */}
      <EarningMilestoneCard paidInr={data.paid_inr} showCta={false} />

      <div className="grid lg:grid-cols-2 gap-5">
        {/* Recharts Breakdown */}
        <Card>
          <CardHeader>
            <CardTitle>Earnings by Category (Simulated ₹)</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            {data.category_breakdown.length === 0 ? (
              <div className="h-full flex items-center justify-center text-sm text-muted-foreground/70">
                Complete your first gig to populate earnings chart.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.category_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => `₹${v}`} />
                  <Tooltip formatter={(v: number) => [`₹${v}`, "Earned (Sim)"]} />
                  <Bar dataKey="amount_inr" fill="#DC2626" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {/* Payment History */}
        <Card>
          <CardHeader>
            <CardTitle>Simulated Payment History</CardTitle>
          </CardHeader>
          <CardContent>
            {data.payment_history.length === 0 ? (
              <p className="text-sm text-muted-foreground py-8 text-center">No payment records yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead className="border-b border-border text-muted-foreground">
                    <tr>
                      <th className="py-2 text-left">Gig</th>
                      <th className="py-2 text-left">Escrow</th>
                      <th className="py-2 text-left">Payment</th>
                      <th className="py-2 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/70">
                    {data.payment_history.map((p) => (
                      <tr key={p.id}>
                        <td className="py-2.5 pr-2">
                          <p className="font-medium text-foreground">{p.gig_title}</p>
                          <p className="text-muted-foreground/70">
                            {p.reference_note || formatDate(p.updated_at)}
                          </p>
                        </td>
                        <td className="py-2.5 pr-2">
                          <EscrowStatusBadge status={p.escrow.status} />
                        </td>
                        <td className="py-2.5 pr-2">
                          <PaymentStatusBadge status={p.status} />
                        </td>
                        <td className="py-2.5 text-right font-bold tabular-nums">
                          {formatINR(p.amount_inr)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
