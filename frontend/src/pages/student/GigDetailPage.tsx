import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, CheckCircle2, Flag, Shield } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Gig } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import { formatINR } from "@/lib/utils";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Label,
  Progress,
  Select,
  Skeleton,
  Textarea,
} from "@/components/ui/primitives";
import { MatchScoreBadge, RiskBadge, VerificationBadge } from "@/components/StatusBadges";

export function GigDetailPage() {
  const { gigId } = useParams();
  const { session, actorHeaders } = useAuth();
  const studentId = session?.profileId;
  const qc = useQueryClient();

  const [applyOpen, setApplyOpen] = useState(false);
  const [pitch, setPitch] = useState("");
  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState("upfront_fee");
  const [reportDetails, setReportDetails] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const { data: gig, isLoading, isError } = useQuery({
    queryKey: ["gig", gigId, studentId],
    queryFn: () =>
      apiRequest<Gig>(`/gigs/${gigId}${studentId ? `?student_id=${studentId}` : ""}`),
  });

  const applyMutation = useMutation({
    mutationFn: () =>
      apiRequest(
        "/applications",
        {
          method: "POST",
          body: JSON.stringify({
            gig_id: Number(gigId),
            student_id: studentId,
            pitch_note: pitch,
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setApplyOpen(false);
      setNotice("Application submitted! Track progress in Application Tracker.");
      qc.invalidateQueries({ queryKey: ["gig", gigId, studentId] });
      qc.invalidateQueries({ queryKey: ["student-dashboard", studentId] });
      qc.invalidateQueries({ queryKey: ["gigs"] });
    },
  });

  const reportMutation = useMutation({
    mutationFn: () =>
      apiRequest(
        `/gigs/${gigId}/report`,
        {
          method: "POST",
          body: JSON.stringify({ reason: reportReason, details: reportDetails }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setReportOpen(false);
      setReportDetails("");
      setNotice("Listing report submitted to Admin review queue.");
    },
  });

  if (isLoading) return <Skeleton className="h-96 w-full" />;
  if (isError || !gig) return <Alert variant="destructive">Gig not found.</Alert>;

  const openGuidedApply = () => {
    const matched = gig.match?.matched_skills.join(", ") || "my coursework skills";
    setPitch(
      `Hi ${gig.employer.organization_name}, I am excited to apply for "${gig.title}". ` +
        `I bring hands-on practice with ${matched} and can commit ${gig.required_hours_per_week} hrs/week ` +
        `to deliver quality work on time.`
    );
    setApplyOpen(true);
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-2">
        <Link to="/student/gigs" className="text-sm text-red-600 dark:text-red-400 hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="h-4 w-4" /> Back to Find Gigs
        </Link>
        <Button variant="outline" size="sm" onClick={() => setReportOpen((v) => !v)}>
          <Flag className="h-3.5 w-3.5" /> Report Listing
        </Button>
      </div>

      {notice && <Alert variant="success">{notice}</Alert>}

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Left Main Content */}
        <div className="lg:col-span-2 space-y-5">
          <Card>
            <CardHeader>
              <div className="flex flex-wrap gap-2 mb-1">
                {gig.is_beginner_friendly && <Badge variant="info">Beginner Friendly</Badge>}
                <Badge variant="outline">{gig.category}</Badge>
                <RiskBadge level={gig.risk_level} />
              </div>
              <CardTitle className="text-2xl">{gig.title}</CardTitle>
              <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                <span>{gig.employer.organization_name}</span>
                <VerificationBadge status={gig.employer.verification_status} />
                <span className="text-xs text-muted-foreground/70">(Simulated Demo Employer)</span>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <h4 className="text-sm font-semibold text-foreground mb-1">Description</h4>
                <p className="text-sm text-foreground/85 leading-relaxed">{gig.description}</p>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-foreground mb-1">Deliverables</h4>
                <p className="text-sm text-foreground/85">{gig.deliverables}</p>
              </div>
              <div>
                <h4 className="text-sm font-semibold text-foreground mb-2">Required Skills</h4>
                <div className="flex flex-wrap gap-2">
                  {gig.required_skills.map((rs) => {
                    const isMatched = gig.match?.matched_skills.includes(rs.name);
                    return (
                      <Badge key={rs.id} variant={isMatched ? "success" : "warning"}>
                        {isMatched ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : (
                          <AlertTriangle className="h-3 w-3" />
                        )}
                        {rs.name} • {rs.min_proficiency}
                      </Badge>
                    );
                  })}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Trust & Fraud-Risk Panel */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Shield className="h-4 w-4 text-red-600 dark:text-red-400" /> Trust & Fraud-Risk Indicators
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {gig.risk_indicators.map((ind, i) => (
                <Alert
                  key={i}
                  variant={
                    ind.level === "high"
                      ? "destructive"
                      : ind.level === "caution"
                        ? "warning"
                        : "success"
                  }
                >
                  {ind.message}
                </Alert>
              ))}
              <p className="text-[11px] text-muted-foreground pt-1">
                Automated indicators are transparent heuristic aids — not fraud accusations or
                formal background verification.
              </p>
            </CardContent>
          </Card>

          {applyOpen && (
            <Card className="border-red-500/50">
              <CardHeader>
                <CardTitle>Guided Application Pitch</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <Label htmlFor="pitch">
                  Customize your pitch (pre-filled from your Skill Passport)
                </Label>
                <Textarea
                  id="pitch"
                  value={pitch}
                  onChange={(e) => setPitch(e.target.value)}
                  rows={4}
                />
                {applyMutation.isError && (
                  <Alert variant="destructive">{(applyMutation.error as Error).message}</Alert>
                )}
                <div className="flex justify-end gap-2">
                  <Button variant="ghost" onClick={() => setApplyOpen(false)}>
                    Cancel
                  </Button>
                  <Button
                    disabled={pitch.trim().length < 15 || applyMutation.isPending}
                    onClick={() => applyMutation.mutate()}
                  >
                    {applyMutation.isPending ? "Submitting..." : "Submit Application"}
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}

          {reportOpen && (
            <Card className="border-amber-300">
              <CardHeader>
                <CardTitle>Report Suspicious Listing</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <Label htmlFor="reason">Reason</Label>
                  <Select
                    id="reason"
                    value={reportReason}
                    onChange={(e) => setReportReason(e.target.value)}
                  >
                    <option value="upfront_fee">Upfront fee requested</option>
                    <option value="unsafe_payment_request">Unsafe payment/OTP request</option>
                    <option value="unrealistic_pay">Unrealistic compensation claim</option>
                    <option value="missing_employer_info">Missing employer details</option>
                    <option value="other">Other concern</option>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="rep-det">Details (optional)</Label>
                  <Textarea
                    id="rep-det"
                    value={reportDetails}
                    onChange={(e) => setReportDetails(e.target.value)}
                  />
                </div>
                <div className="flex justify-end gap-2">
                  <Button variant="ghost" onClick={() => setReportOpen(false)}>
                    Cancel
                  </Button>
                  <Button variant="destructive" onClick={() => reportMutation.mutate()}>
                    Submit Report
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Right Sticky Column */}
        <div className="space-y-5">
          <Card>
            <CardContent className="p-5 space-y-4">
              <div>
                <p className="text-xs text-muted-foreground">Fixed Gig Budget (Simulated Escrow)</p>
                <p className="text-3xl font-bold text-foreground tabular-nums">
                  {formatINR(gig.budget_inr)}
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  {gig.duration_days} days • {gig.required_hours_per_week} hrs/week •{" "}
                  <span className="capitalize">{gig.required_experience}</span>
                </p>
              </div>
              {gig.already_applied ? (
                <Link to="/student/applications" className="block">
                  <Button variant="outline" className="w-full">
                    Already Applied • View Tracker
                  </Button>
                </Link>
              ) : (
                <Button className="w-full" size="lg" onClick={openGuidedApply}>
                  Apply Now
                </Button>
              )}
              <p className="text-[11px] text-muted-foreground text-center">
                Protected by backend-controlled simulated escrow (no real funds held).
              </p>
            </CardContent>
          </Card>

          {gig.match && (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-base">Explainable Match Fit</CardTitle>
                  <MatchScoreBadge score={gig.match.overall_score} />
                </div>
                <p className="text-xs text-muted-foreground">{gig.match.fit_label}</p>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                {[
                  { label: "Skill Coverage (40%)", value: gig.match.components.skill_coverage },
                  {
                    label: "Semantic Relevance — MiniLM (30%)",
                    value: gig.match.components.semantic_relevance,
                  },
                  {
                    label: "Availability Compatibility (15%)",
                    value: gig.match.components.availability_compatibility,
                  },
                  {
                    label: "Experience Compatibility (15%)",
                    value: gig.match.components.experience_compatibility,
                  },
                ].map((bar) => (
                  <div key={bar.label}>
                    <div className="flex justify-between mb-1">
                      <span className="text-muted-foreground">{bar.label}</span>
                      <span className="font-semibold tabular-nums">{bar.value.toFixed(0)}/100</span>
                    </div>
                    <Progress value={bar.value} className="h-2" />
                  </div>
                ))}

                <ul className="space-y-1 pt-2 border-t border-border/70 list-disc pl-4 text-foreground/85">
                  {gig.match.explanation_bullets.map((b, i) => (
                    <li key={i}>{b}</li>
                  ))}
                </ul>

                {gig.match.cold_start_prompt && (
                  <Alert variant="warning">{gig.match.cold_start_prompt}</Alert>
                )}

                <p className="text-[11px] text-muted-foreground italic">{gig.match.disclaimer}</p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
