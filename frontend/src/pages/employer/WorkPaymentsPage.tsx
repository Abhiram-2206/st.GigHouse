import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "@/api/client";
import type { EscrowRecord, PaymentRecord, WorkAssignment } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import { formatINR } from "@/lib/utils";
import { Alert, Button, Card, CardContent, Skeleton } from "@/components/ui/primitives";
import {
  EscrowStatusBadge,
  PaymentStatusBadge,
  WorkStatusBadge,
} from "@/components/StatusBadges";
import { DeliverableViewer } from "@/components/deliverables/DeliverableViewer";

interface WorkPaymentRow {
  work_assignment_id: number;
  application_id: number;
  gig_id: number;
  gig_title: string;
  student_id: number;
  student_name: string;
  has_approved_forwarded_deliverable?: boolean;
  work: WorkAssignment;
  escrow: EscrowRecord;
  payment: PaymentRecord | null;
}

export function WorkPaymentsPage() {
  const { session, actorHeaders } = useAuth();
  const empId = session?.profileId;
  const qc = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);

  const { data: rows, isLoading } = useQuery({
    queryKey: ["employer-work-payments", empId],
    queryFn: () =>
      apiRequest<WorkPaymentRow[]>(`/employers/${empId}/work-payments`, {}, actorHeaders),
    enabled: Boolean(empId),
  });

  const { data: forwardedDeliverables } = useQuery({
    queryKey: ["employer-deliverables", empId],
    queryFn: () => apiRequest<any[]>(`/employers/${empId}/deliverables`),
    enabled: Boolean(empId),
  });

  const reviewDeliverable = useMutation({
    mutationFn: ({ id, decision, feedback }: { id: number; decision: string; feedback: string }) =>
      apiRequest(`/deliverables/${id}/employer-review`, {
        method: "PATCH",
        body: JSON.stringify({ decision, feedback }),
      }),
    onSuccess: () => {
      setNotice("Deliverable quality decision saved!");
      qc.invalidateQueries({ queryKey: ["employer-deliverables", empId] });
      invalidate();
    },
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["employer-work-payments", empId] });
    qc.invalidateQueries({ queryKey: ["employer-dashboard", empId] });
    qc.invalidateQueries({ queryKey: ["student-earnings"] });
    qc.invalidateQueries({ queryKey: ["student-dashboard"] });
    qc.invalidateQueries({ queryKey: ["student-applications"] });
  };

  const completeWork = useMutation({
    mutationFn: (workId: number) =>
      apiRequest(
        `/work-assignments/${workId}`,
        { method: "PATCH", body: JSON.stringify({ status: "completed" }) },
        actorHeaders
      ),
    onSuccess: () => {
      setNotice("Work marked completed. You can now release simulated escrow.");
      invalidate();
    },
  });

  const releaseEscrow = useMutation({
    mutationFn: (escrowId: number) =>
      apiRequest(
        `/escrow/${escrowId}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            status: "released",
            note: "Simulated escrow released after work completion.",
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setNotice("Simulated escrow released! Update payment status to Paid.");
      invalidate();
    },
  });

  const updatePayment = useMutation({
    mutationFn: ({ paymentId, status }: { paymentId: number; status: "processing" | "paid" }) =>
      apiRequest(
        `/payments/${paymentId}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            status,
            reference_note: status === "paid" ? "DEMO-TXN-500" : "DEMO-PROC",
          }),
        },
        actorHeaders
      ),
    onSuccess: (_, vars) => {
      setNotice(
        vars.status === "paid"
          ? "Simulated payment marked Paid! Student earnings dashboard updated."
          : "Payment status moved to Processing."
      );
      invalidate();
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Work, Escrow & Payment Management</h1>
        <p className="text-sm text-muted-foreground">
          Confirm deliverable completion, trigger backend-controlled simulated escrow release, and
          update payment status.
        </p>
      </div>

      <Alert variant="warning">
        <strong>Simulated Escrow & Payments:</strong> Transitions are strictly backend-controlled
        and recorded in immutable audit logs. Students cannot release funds themselves. No real
        money is processed.
      </Alert>

      {notice && <Alert variant="success">{notice}</Alert>}
      {(completeWork.isError || releaseEscrow.isError || updatePayment.isError) && (
        <Alert variant="destructive">
          {((completeWork.error || releaseEscrow.error || updatePayment.error) as Error).message}
        </Alert>
      )}

      {!rows || rows.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center text-sm text-muted-foreground">
            No assigned gigs yet. Shortlist and assign an applicant to create a simulated escrow
            hold.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {rows.map((row) => (
            <Card key={row.work_assignment_id}>
              <CardContent className="p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-foreground">{row.gig_title}</h3>
                    <p className="text-xs text-muted-foreground">
                      Student: <strong>{row.student_name}</strong> • Amount:{" "}
                      <strong className="tabular-nums">{formatINR(row.escrow.amount_inr)}</strong>
                    </p>
                    {row.work.submission_note && (
                      <p className="text-xs text-muted-foreground mt-1">
                        Deliverable note: {row.work.submission_note}
                      </p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <WorkStatusBadge status={row.work.status} />
                    <EscrowStatusBadge status={row.escrow.status} />
                    {row.payment && <PaymentStatusBadge status={row.payment.status} />}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                  {!row.has_approved_forwarded_deliverable ? (
                    <Alert variant="info" className="w-full py-2">
                      <strong>Pending Deliverable Gate:</strong> &ldquo;Mark Work Completed&rdquo;
                      and &ldquo;Release Simulated Escrow&rdquo; unlock only after Admin shortlists
                      the student&apos;s final deliverable and you approve its quality below.
                    </Alert>
                  ) : (
                    <>
                      {row.work.status !== "completed" && (
                        <Button
                          size="sm"
                          onClick={() => completeWork.mutate(row.work_assignment_id)}
                        >
                          1. Mark Work Completed
                        </Button>
                      )}
                      {row.escrow.status === "held" && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => releaseEscrow.mutate(row.escrow.id)}
                        >
                          2. Release Simulated Escrow
                        </Button>
                      )}
                    </>
                  )}
                  {row.payment &&
                    row.escrow.status === "released" &&
                    row.payment.status === "pending" && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          updatePayment.mutate({
                            paymentId: row.payment!.id,
                            status: "processing",
                          })
                        }
                      >
                        Mark Processing
                      </Button>
                    )}
                  {row.payment &&
                    row.escrow.status === "released" &&
                    row.payment.status !== "paid" && (
                      <Button
                        size="sm"
                        variant="success"
                        onClick={() =>
                          updatePayment.mutate({
                            paymentId: row.payment!.id,
                            status: "paid",
                          })
                        }
                      >
                        3. Mark Paid (Simulated)
                      </Button>
                    )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Admin-Forwarded Deliverable Quality Review */}
      <div className="space-y-3 pt-4">
        <h2 className="text-lg font-bold text-foreground">
          Admin-Screened Deliverables (Ready for Quality Review)
        </h2>
        {!forwardedDeliverables || forwardedDeliverables.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center text-sm text-muted-foreground">
              No deliverables have been screened and forwarded by Admin yet.
            </CardContent>
          </Card>
        ) : (
          forwardedDeliverables.map((d) => (
            <Card key={d.id}>
              <CardContent className="p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-foreground">
                      {d.gig_title} — v{d.version_number}
                    </h3>
                    <p className="text-xs text-muted-foreground">
                      By {d.student_name} • Elapsed: {d.elapsed_hours?.toFixed(1) ?? "—"}h •{" "}
                      {d.is_on_time ? "On Time" : "Past Deadline"}
                    </p>
                  </div>
                  <WorkStatusBadge status={d.employer_decision === "approved" ? "completed" : "submitted"} />
                </div>
                <p className="text-xs text-muted-foreground">{d.description}</p>
                <DeliverableViewer files={d.files || []} externalUrls={d.external_urls || []} />
                {d.status === "forwarded_to_employer" && (
                  <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                    <Button
                      size="sm"
                      variant="success"
                      onClick={() =>
                        reviewDeliverable.mutate({
                          id: d.id,
                          decision: "approved",
                          feedback: "Quality approved! Proceeding to simulated escrow release.",
                        })
                      }
                    >
                      Approve Work Quality
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        reviewDeliverable.mutate({
                          id: d.id,
                          decision: "revision_requested",
                          feedback: "Please refine based on campaign brief and resubmit.",
                        })
                      }
                    >
                      Request Revision
                    </Button>
                    <Button
                      size="sm"
                      variant="destructive"
                      onClick={() =>
                        reviewDeliverable.mutate({
                          id: d.id,
                          decision: "rejected",
                          feedback: "Does not meet creative quality requirements.",
                        })
                      }
                    >
                      Reject Work
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
