import { CheckCircle2, IndianRupee, Sparkles, Trophy } from "lucide-react";
import { Link } from "react-router-dom";
import { formatINR } from "@/lib/utils";
import { Badge, Button, Card, CardContent, Progress } from "@/components/ui/primitives";

const MILESTONE_STEP = 500;

export function computeDynamicMilestone(paidEarnings: number) {
  const paid = Math.max(0, Number(paidEarnings || 0));
  const bucket = Math.floor(paid / MILESTONE_STEP);
  const nextTarget = (bucket + 1) * MILESTONE_STEP;
  const previousMilestone = bucket * MILESTONE_STEP;
  const remaining = Math.max(0, Number((nextTarget - paid).toFixed(2)));
  const progressPercentage = Number(Math.min((paid / nextTarget) * 100, 100).toFixed(2));
  return {
    paid,
    nextTarget,
    previousMilestone,
    remaining,
    progressPercentage,
  };
}

export function EarningMilestoneCard({
  paidInr,
  pendingInr = 0,
  escrowHeldInr = 0,
  completedGigs = 0,
  showCta = true,
}: {
  paidInr: number;
  pendingInr?: number;
  escrowHeldInr?: number;
  completedGigs?: number;
  showCta?: boolean;
}) {
  const { paid, nextTarget, previousMilestone, remaining, progressPercentage } =
    computeDynamicMilestone(paidInr);

  return (
    <Card className="border-red-500/30 bg-gradient-to-r from-red-50/90 to-white dark:from-red-950/30 dark:to-card">
      <CardContent className="p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-11 w-11 rounded-xl bg-red-600 text-white flex items-center justify-center shrink-0">
              {previousMilestone >= MILESTONE_STEP ? (
                <Trophy className="h-5 w-5" />
              ) : (
                <IndianRupee className="h-5 w-5" />
              )}
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-red-600 dark:text-red-400">
                Your Earning Journey
              </p>
              <h2 className="text-2xl font-extrabold text-foreground tabular-nums">
                {formatINR(paid)} earned
              </h2>
            </div>
          </div>
          {showCta && (
            <Link to="/student/gigs">
              <Button>
                <Sparkles className="h-4 w-4" />
                {previousMilestone >= MILESTONE_STEP ? "Find Next Gig" : "Browse Starter Gigs"}
              </Button>
            </Link>
          )}
        </div>

        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-foreground tabular-nums">
              Next milestone: {formatINR(nextTarget)}
            </span>
            <span className="text-muted-foreground tabular-nums">
              {formatINR(remaining)} remaining •{" "}
              <strong className="text-red-600 dark:text-red-400">{progressPercentage}%</strong>
            </span>
          </div>
          <Progress value={progressPercentage} />
          {previousMilestone >= MILESTONE_STEP && (
            <div className="pt-0.5">
              <Badge variant="success">
                <CheckCircle2 className="h-3 w-3" /> Previous milestone achieved:{" "}
                {formatINR(previousMilestone)}
              </Badge>
            </div>
          )}
          <p className="text-[11px] text-muted-foreground">
            Calculated strictly from actual paid earnings (pending &amp; escrow-held amounts do not
            count toward milestones).
          </p>
        </div>

        {showCta && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs pt-1">
            <div className="rounded-xl bg-card border border-border p-2.5">
              <span className="text-muted-foreground">Paid (Simulated)</span>
              <p className="text-base font-bold text-emerald-700 dark:text-emerald-400 tabular-nums">
                {formatINR(paid)}
              </p>
            </div>
            <div className="rounded-xl bg-card border border-border p-2.5">
              <span className="text-muted-foreground">Pending Payment</span>
              <p className="text-base font-bold text-amber-700 dark:text-amber-400 tabular-nums">
                {formatINR(pendingInr)}
              </p>
            </div>
            <div className="rounded-xl bg-card border border-border p-2.5">
              <span className="text-muted-foreground">Escrow Held (Sim)</span>
              <p className="text-base font-bold text-red-600 dark:text-red-400 tabular-nums">
                {formatINR(escrowHeldInr)}
              </p>
            </div>
            <div className="rounded-xl bg-card border border-border p-2.5">
              <span className="text-muted-foreground">Completed Gigs</span>
              <p className="text-base font-bold text-foreground tabular-nums">{completedGigs}</p>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
