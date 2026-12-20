import {
  AlertOctagon,
  AlertTriangle,
  BadgeCheck,
  BookmarkCheck,
  Briefcase,
  CheckCircle2,
  Clock,
  IndianRupee,
  Loader2,
  Send,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Tag,
  Undo2,
  Upload,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/primitives";
import type {
  ApplicationStatus,
  EscrowStatus,
  PaymentStatus,
  RiskLevel,
  SkillSource,
  VerificationStatus,
  WorkStatus,
} from "@/api/types";

export function ApplicationStatusBadge({ status }: { status: ApplicationStatus }) {
  const map: Record<ApplicationStatus, { label: string; variant: any; Icon: any }> = {
    applied: { label: "Submitted", variant: "info", Icon: Send },
    submitted: { label: "Submitted", variant: "info", Icon: Send },
    under_admin_review: { label: "Admin Reviewing", variant: "warning", Icon: Clock },
    shortlisted_by_admin: { label: "Shortlisted (Admin)", variant: "default", Icon: BookmarkCheck },
    not_shortlisted_by_admin: { label: "Not Shortlisted", variant: "destructive", Icon: XCircle },
    forwarded_to_employer: { label: "Forwarded to Employer", variant: "default", Icon: Send },
    shortlisted: { label: "Shortlisted", variant: "default", Icon: BookmarkCheck },
    employer_approved: { label: "Employer Approved", variant: "success", Icon: CheckCircle2 },
    employer_rejected: { label: "Employer Rejected", variant: "destructive", Icon: XCircle },
    assigned: { label: "Assigned", variant: "warning", Icon: Briefcase },
    completed: { label: "Completed", variant: "success", Icon: CheckCircle2 },
    rejected: { label: "Rejected", variant: "destructive", Icon: XCircle },
  };
  const { label, variant, Icon } = map[status] || {
    label: status,
    variant: "outline",
    Icon: Clock,
  };
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function WorkStatusBadge({ status }: { status: WorkStatus }) {
  const map: Record<WorkStatus, { label: string; variant: any; Icon: any }> = {
    in_progress: { label: "In Progress", variant: "info", Icon: Clock },
    submitted: { label: "Submitted", variant: "default", Icon: Upload },
    completed: { label: "Completed", variant: "success", Icon: CheckCircle2 },
  };
  const { label, variant, Icon } = map[status];
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function EscrowStatusBadge({ status }: { status: EscrowStatus }) {
  const map: Record<EscrowStatus, { label: string; variant: any; Icon: any }> = {
    held: { label: "Escrow Held (Sim)", variant: "warning", Icon: Shield },
    released: { label: "Escrow Released (Sim)", variant: "success", Icon: ShieldCheck },
    refunded: { label: "Refunded (Sim)", variant: "outline", Icon: Undo2 },
  };
  const { label, variant, Icon } = map[status];
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function PaymentStatusBadge({ status }: { status: PaymentStatus }) {
  const map: Record<PaymentStatus, { label: string; variant: any; Icon: any }> = {
    pending: { label: "Pending", variant: "warning", Icon: Clock },
    processing: { label: "Processing", variant: "info", Icon: Loader2 },
    paid: { label: "Paid (Sim)", variant: "success", Icon: IndianRupee },
  };
  const { label, variant, Icon } = map[status];
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  const map: Record<RiskLevel, { label: string; variant: any; Icon: any }> = {
    low: { label: "Low Risk Indicator", variant: "success", Icon: CheckCircle2 },
    caution: { label: "Caution Indicator", variant: "warning", Icon: AlertTriangle },
    high: { label: "High Risk Indicator", variant: "destructive", Icon: AlertOctagon },
  };
  const { label, variant, Icon } = map[level];
  return (
    <Badge variant={variant}>
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function VerificationBadge({ status }: { status: VerificationStatus }) {
  const map: Record<VerificationStatus, { label: string; variant: any; Icon: any }> = {
    verified: { label: "Verified Org", variant: "success", Icon: ShieldCheck },
    demo_verified: { label: "Demo Verified", variant: "success", Icon: ShieldCheck },
    pending_review: { label: "Pending Review", variant: "warning", Icon: Clock },
    additional_info_required: { label: "Info Requested", variant: "warning", Icon: AlertTriangle },
    unverified: { label: "Unverified", variant: "outline", Icon: ShieldAlert },
    rejected: { label: "Rejected", variant: "destructive", Icon: XCircle },
    suspended: { label: "Suspended", variant: "destructive", Icon: AlertOctagon },
  };
  const { label, variant, Icon } = map[status] || {
    label: status,
    variant: "outline",
    Icon: ShieldAlert,
  };
  return (
    <Badge variant={variant} title="Organization verification status (separate from email verification)">
      <Icon className="h-3 w-3" /> {label}
    </Badge>
  );
}

export function SkillSourceBadge({ source }: { source: SkillSource }) {
  if (source === "assessed") {
    return (
      <Badge variant="success" title="Platform Demo Assessment">
        <BadgeCheck className="h-3 w-3" /> Assessed (Demo)
      </Badge>
    );
  }
  return (
    <Badge variant="outline">
      <Tag className="h-3 w-3" /> Self-Reported
    </Badge>
  );
}

export function MatchScoreBadge({ score }: { score: number }) {
  const variant = score >= 75 ? "success" : score >= 55 ? "default" : "warning";
  return (
    <Badge variant={variant} className="tabular-nums font-semibold">
      Fit: {Math.round(score)}/100
    </Badge>
  );
}
