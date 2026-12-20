import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCircle2, Mail, Send, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Application, Gig, VerificationStatus } from "@/api/types";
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
  Input,
  Label,
  Select,
  Skeleton,
  Textarea,
} from "@/components/ui/primitives";
import {
  ApplicationStatusBadge,
  MatchScoreBadge,
  RiskBadge,
  VerificationBadge,
} from "@/components/StatusBadges";
import { DeliverableViewer } from "@/components/deliverables/DeliverableViewer";
import { StudentProfileModal } from "@/components/StudentProfileModal";
import type { StudentProfile } from "@/api/types";

// --- 1. In-App Notifications (Student / Employer / Admin) ---

export function NotificationsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () =>
      apiRequest<{
        unread_count: number;
        items: {
          id: number;
          title: string;
          message: string;
          related_entity_type: string | null;
          is_read: boolean;
          created_at: string;
        }[];
      }>("/notifications"),
  });

  const markRead = useMutation({
    mutationFn: (id: number) => apiRequest(`/notifications/${id}/read`, { method: "PATCH" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["nav-badges"] });
    },
  });

  const markAllRead = useMutation({
    mutationFn: () => apiRequest("/notifications/read-all", { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["nav-badges"] });
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Notifications</h1>
          <p className="text-sm text-muted-foreground">
            Updates across applications, Admin screening, deliverables, messages, and simulated
            payments.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="default">{data?.unread_count ?? 0} Unread</Badge>
          {(data?.unread_count ?? 0) > 0 && (
            <Button size="sm" variant="outline" onClick={() => markAllRead.mutate()}>
              Mark all read
            </Button>
          )}
        </div>
      </div>

      {!data || data.items.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center text-sm text-muted-foreground">
            <Bell className="h-6 w-6 mx-auto mb-2 opacity-50" />
            No notifications yet.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-2.5">
          {data.items.map((n) => (
            <Card key={n.id} className={n.is_read ? "opacity-75" : "border-red-500/40"}>
              <CardContent className="p-4 flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-foreground">{n.title}</span>
                    {!n.is_read && <Badge variant="default">New</Badge>}
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{n.message}</p>
                  <p className="text-[11px] text-muted-foreground/70 mt-1">
                    {formatDate(n.created_at)}
                  </p>
                </div>
                {!n.is_read && (
                  <Button size="sm" variant="outline" onClick={() => markRead.mutate(n.id)}>
                    Mark read
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

// --- 2. Employer Private Organization Profile ---

interface PrivateEmployerProfile {
  id: number;
  organization_name: string;
  organization_type: string;
  description: string;
  official_email: string;
  operating_address: string;
  contact_person_name: string;
  contact_person_designation: string;
  business_phone: string;
  website_url: string;
  social_url: string;
  email_verified: boolean;
  verification_status: VerificationStatus;
  verification_note: string | null;
}

export function EmployerProfilePage() {
  const { session } = useAuth();
  const empId = session?.profileId;
  const qc = useQueryClient();
  const [saved, setSaved] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["employer-private-profile", empId],
    queryFn: () => apiRequest<PrivateEmployerProfile>(`/employers/${empId}/profile`),
    enabled: Boolean(empId),
  });

  const [form, setForm] = useState<Partial<PrivateEmployerProfile>>({});

  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/employers/${empId}/profile`, {
        method: "PUT",
        body: JSON.stringify({
          organization_name: form.organization_name,
          organization_type: form.organization_type,
          description: form.description,
          official_email: form.official_email,
          operating_address: form.operating_address,
          contact_person_name: form.contact_person_name,
          contact_person_designation: form.contact_person_designation,
          business_phone: form.business_phone,
          website_url: form.website_url,
          social_url: form.social_url,
        }),
      }),
    onSuccess: () => {
      setSaved(true);
      qc.invalidateQueries({ queryKey: ["employer-private-profile", empId] });
    },
  });

  if (isLoading || !data) return <Skeleton className="h-96 w-full" />;

  return (
    <div className="max-w-3xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Organization Profile</h1>
          <p className="text-sm text-muted-foreground">
            Private contact details are visible only to st.GigHouse Admin — never exposed publicly
            to students.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge variant={data.email_verified ? "success" : "warning"}>
            Email: {data.email_verified ? "Verified" : "Unverified"}
          </Badge>
          <VerificationBadge status={data.verification_status} />
        </div>
      </div>

      {saved && <Alert variant="success">Organization profile saved successfully.</Alert>}
      {data.verification_note && (
        <Alert variant="info">
          <strong>Admin Note:</strong> {data.verification_note}
        </Alert>
      )}
      {saveMutation.isError && (
        <Alert variant="destructive">{(saveMutation.error as Error).message}</Alert>
      )}

      <Card>
        <CardContent className="p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <Label>Organization Name</Label>
              <Input
                value={form.organization_name || ""}
                onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
              />
            </div>
            <div>
              <Label>Category / Type</Label>
              <Input
                value={form.organization_type || ""}
                onChange={(e) => setForm({ ...form, organization_type: e.target.value })}
              />
            </div>
            <div>
              <Label>Contact Person Name</Label>
              <Input
                value={form.contact_person_name || ""}
                onChange={(e) => setForm({ ...form, contact_person_name: e.target.value })}
              />
            </div>
            <div>
              <Label>Designation</Label>
              <Input
                value={form.contact_person_designation || ""}
                onChange={(e) => setForm({ ...form, contact_person_designation: e.target.value })}
              />
            </div>
            <div>
              <Label>Official Email</Label>
              <Input
                value={form.official_email || ""}
                onChange={(e) => setForm({ ...form, official_email: e.target.value })}
              />
            </div>
            <div>
              <Label>Business Phone (Private)</Label>
              <Input
                value={form.business_phone || ""}
                onChange={(e) => setForm({ ...form, business_phone: e.target.value })}
              />
            </div>
            <div>
              <Label>Website URL</Label>
              <Input
                placeholder="https://..."
                value={form.website_url || ""}
                onChange={(e) => setForm({ ...form, website_url: e.target.value })}
              />
            </div>
            <div>
              <Label>Official Social URL</Label>
              <Input
                placeholder="https://..."
                value={form.social_url || ""}
                onChange={(e) => setForm({ ...form, social_url: e.target.value })}
              />
            </div>
          </div>
          <div>
            <Label>Operating Address (Private)</Label>
            <Input
              value={form.operating_address || ""}
              onChange={(e) => setForm({ ...form, operating_address: e.target.value })}
            />
          </div>
          <div>
            <Label>Organization Description</Label>
            <Textarea
              value={form.description || ""}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            {saveMutation.isPending ? "Saving..." : "Save Organization Profile"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

// --- 3. Shared Admin ↔ Employer Messaging Inbox ---

interface ThreadItem {
  id: number;
  employer_id: number;
  employer_name: string;
  subject: string;
  status: string;
  unread_count: number;
  messages: { id: number; sender_role: string; body: string; created_at: string }[];
}

export function MessagingInbox({ isAdmin = false }: { isAdmin?: boolean }) {
  const { session } = useAuth();
  const qc = useQueryClient();
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [targetEmpId, setTargetEmpId] = useState("");
  const [replyText, setReplyText] = useState<Record<number, string>>({});

  const { data: threads, isLoading } = useQuery({
    queryKey: ["threads"],
    queryFn: () => apiRequest<ThreadItem[]>("/threads"),
  });

  const { data: employers } = useQuery({
    queryKey: ["admin-employers-min"],
    queryFn: () => apiRequest<PrivateEmployerProfile[]>("/admin/employers"),
    enabled: isAdmin,
  });

  const createThread = useMutation({
    mutationFn: () =>
      apiRequest("/threads", {
        method: "POST",
        body: JSON.stringify({
          employer_id: isAdmin ? Number(targetEmpId) : session?.profileId,
          subject,
          body,
        }),
      }),
    onSuccess: () => {
      setSubject("");
      setBody("");
      qc.invalidateQueries({ queryKey: ["threads"] });
    },
  });

  const sendReply = useMutation({
    mutationFn: ({ threadId, text }: { threadId: number; text: string }) =>
      apiRequest(`/threads/${threadId}/messages`, {
        method: "POST",
        body: JSON.stringify({ body: text }),
      }),
    onSuccess: (_, vars) => {
      setReplyText((prev) => ({ ...prev, [vars.threadId]: "" }));
      qc.invalidateQueries({ queryKey: ["threads"] });
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">
          {isAdmin ? "Employer Communications" : "Admin Inbox"}
        </h1>
        <p className="text-sm text-muted-foreground">
          Secure internal messaging between st.GigHouse Admin and Employers (never exposed to
          students).
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Start New Message Thread</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {isAdmin && (
            <Select value={targetEmpId} onChange={(e) => setTargetEmpId(e.target.value)}>
              <option value="">Select Employer...</option>
              {(employers || []).map((e) => (
                <option key={e.id} value={e.id}>
                  {e.organization_name}
                </option>
              ))}
            </Select>
          )}
          <Input
            placeholder="Subject (e.g., Clarification on gig deliverables)"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
          />
          <Textarea
            placeholder="Write your message..."
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
          <Button
            size="sm"
            disabled={!subject.trim() || !body.trim() || (isAdmin && !targetEmpId)}
            onClick={() => createThread.mutate()}
          >
            <Send className="h-3.5 w-3.5" /> Send Message
          </Button>
        </CardContent>
      </Card>

      {(threads || []).length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-sm text-muted-foreground">
            <Mail className="h-6 w-6 mx-auto mb-2 opacity-50" />
            No message threads yet.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {(threads || []).map((t) => (
            <Card key={t.id}>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-base">{t.subject}</CardTitle>
                  <Badge variant="outline">{t.employer_name}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {t.messages.map((m) => (
                    <div
                      key={m.id}
                      className={`rounded-xl p-3 text-xs ${
                        m.sender_role === "admin"
                          ? "bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900"
                          : "bg-surface border border-border"
                      }`}
                    >
                      <div className="flex justify-between mb-1 font-semibold">
                        <span className="capitalize">{m.sender_role}</span>
                        <span className="text-muted-foreground font-normal">
                          {formatDate(m.created_at)}
                        </span>
                      </div>
                      <p className="text-foreground">{m.body}</p>
                    </div>
                  ))}
                </div>
                <div className="flex gap-2">
                  <Input
                    placeholder="Write a reply..."
                    value={replyText[t.id] || ""}
                    onChange={(e) =>
                      setReplyText((prev) => ({ ...prev, [t.id]: e.target.value }))
                    }
                  />
                  <Button
                    size="sm"
                    disabled={!(replyText[t.id] || "").trim()}
                    onClick={() => sendReply.mutate({ threadId: t.id, text: replyText[t.id] })}
                  >
                    Reply
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

// --- 4. Complete Admin Mediator Console ---

type TabId = "overview" | "employers" | "gigs" | "applications" | "deliverables" | "inbox";

export function AdminMediatorPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<TabId>("overview");
  const [note, setNote] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [inspectedStudent, setInspectedStudent] = useState<StudentProfile | null>(null);

  const { data: overview } = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => apiRequest<Record<string, number>>("/admin/overview"),
  });
  const { data: employers } = useQuery({
    queryKey: ["admin-employers"],
    queryFn: () => apiRequest<(PrivateEmployerProfile & { gig_count: number })[]>("/admin/employers"),
    enabled: tab === "employers",
  });
  const { data: gigs } = useQuery({
    queryKey: ["admin-reviews"],
    queryFn: () => apiRequest<Gig[]>("/admin/reviews"),
    enabled: tab === "gigs",
  });
  const { data: applications } = useQuery({
    queryKey: ["admin-applications"],
    queryFn: () => apiRequest<Application[]>("/admin/applications"),
    enabled: tab === "applications",
  });
  const { data: deliverables } = useQuery({
    queryKey: ["admin-deliverables"],
    queryFn: () => apiRequest<any[]>("/admin/deliverables"),
    enabled: tab === "deliverables",
  });

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["admin-overview"] });
    qc.invalidateQueries({ queryKey: ["admin-employers"] });
    qc.invalidateQueries({ queryKey: ["admin-reviews"] });
    qc.invalidateQueries({ queryKey: ["admin-applications"] });
    qc.invalidateQueries({ queryKey: ["admin-deliverables"] });
    qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    qc.invalidateQueries({ queryKey: ["gigs"] });
  };

  const verifyEmp = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) =>
      apiRequest(`/admin/employers/${id}/verify`, {
        method: "PATCH",
        body: JSON.stringify({
          verification_status: status,
          reason: note || `Status updated to ${status} by Admin.`,
        }),
      }),
    onSuccess: () => {
      setFeedback("Employer verification status updated & logged.");
      setNote("");
      invalidateAll();
    },
  });

  const decideGig = useMutation({
    mutationFn: ({ id, action }: { id: number; action: string }) =>
      apiRequest(`/admin/gigs/${id}/decision`, {
        method: "PATCH",
        body: JSON.stringify({
          action,
          reason: note || `Admin action: ${action}`,
        }),
      }),
    onSuccess: () => {
      setFeedback("Gig decision saved & notified employer.");
      setNote("");
      invalidateAll();
    },
  });

  const screenApp = useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: string }) =>
      apiRequest(`/admin/applications/${id}/screen`, {
        method: "PATCH",
        body: JSON.stringify({
          decision,
          note: note || `Admin screening: ${decision}`,
        }),
      }),
    onSuccess: () => {
      setFeedback("Application screening decision recorded.");
      setNote("");
      invalidateAll();
    },
  });

  const screenDeliverable = useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: string }) =>
      apiRequest(`/admin/deliverables/${id}/screen`, {
        method: "PATCH",
        body: JSON.stringify({
          decision,
          note: note || `Admin completeness screening: ${decision}`,
        }),
      }),
    onSuccess: () => {
      setFeedback("Deliverable screening decision recorded.");
      setNote("");
      invalidateAll();
    },
  });

  const tabs: { id: TabId; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "employers", label: "Employers & Verification" },
    { id: "gigs", label: "Gig Approvals" },
    { id: "applications", label: "Application Screening" },
    { id: "deliverables", label: "Deliverable Review" },
    { id: "inbox", label: "Employer Inbox" },
  ];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
          <ShieldCheck className="h-6 w-6 text-red-600" /> Admin Mediator Console
        </h1>
        <p className="text-sm text-muted-foreground">
          Screen employers, approve gigs, shortlist student applications, verify deliverable
          compliance, and communicate with employers.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <Button
            key={t.id}
            size="sm"
            variant={tab === t.id ? "default" : "outline"}
            onClick={() => {
              setTab(t.id);
              setFeedback(null);
            }}
          >
            {t.label}
          </Button>
        ))}
      </div>

      {feedback && <Alert variant="success">{feedback}</Alert>}

      {tab !== "overview" && tab !== "inbox" && (
        <Input
          placeholder="Optional decision reason / note (required for reject, request changes, suspend)..."
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      )}

      {tab === "overview" && overview && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {[
            ["Pending Gig Approvals", overview.pending_gig_approvals],
            ["Verified Employers", overview.verified_employers],
            ["Pending Emp. Verification", overview.pending_employer_verification],
            ["Apps Awaiting Screening", overview.applications_awaiting_review],
            ["Apps Shortlisted", overview.applications_shortlisted],
            ["Apps Awaiting Employer", overview.applications_awaiting_employer],
            ["Deliverables to Screen", overview.deliverables_awaiting_review],
            ["Deliverables Forwarded", overview.deliverables_forwarded],
            ["Completed Gigs", overview.completed_gigs],
            ["Pending Sim. Payments", overview.pending_simulated_payments],
            ["Escrow Held (Sim ₹)", formatINR(overview.escrow_held_inr || 0)],
            ["Open Reports", overview.open_reports],
          ].map(([label, val]) => (
            <Card key={String(label)}>
              <CardContent className="p-4">
                <p className="text-xs text-muted-foreground">{label}</p>
                <p className="text-2xl font-bold tabular-nums text-foreground mt-1">{val}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {tab === "employers" && (
        <div className="space-y-3">
          {(employers || []).map((e) => (
            <Card key={e.id}>
              <CardContent className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-foreground">{e.organization_name}</h3>
                    <p className="text-xs text-muted-foreground">
                      {e.contact_person_name} ({e.contact_person_designation || "Representative"}) •{" "}
                      {e.official_email} • {e.business_phone || "No phone"} • {e.gig_count} gig(s)
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Badge variant={e.email_verified ? "success" : "warning"}>
                      Email: {e.email_verified ? "Verified" : "Unverified"}
                    </Badge>
                    <VerificationBadge status={e.verification_status} />
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                  <Button size="sm" variant="success" onClick={() => verifyEmp.mutate({ id: e.id, status: "verified" })}>
                    Approve Verified
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => verifyEmp.mutate({ id: e.id, status: "additional_info_required" })}>
                    Request Info
                  </Button>
                  <Button size="sm" variant="destructive" onClick={() => verifyEmp.mutate({ id: e.id, status: "rejected" })}>
                    Reject
                  </Button>
                  <Button size="sm" variant="destructive" onClick={() => verifyEmp.mutate({ id: e.id, status: "suspended" })}>
                    Suspend
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {tab === "gigs" && (
        <div className="space-y-3">
          {(gigs || []).map((g) => (
            <Card key={g.id}>
              <CardContent className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-foreground">{g.title}</h3>
                    <p className="text-xs text-muted-foreground">
                      {g.employer.organization_name} • {formatINR(g.budget_inr)} • Lifecycle:{" "}
                      <strong>{g.lifecycle_status || g.review_status}</strong>
                    </p>
                  </div>
                  <RiskBadge level={g.risk_level} />
                </div>
                <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                  <Button size="sm" variant="success" onClick={() => decideGig.mutate({ id: g.id, action: "approve" })}>
                    Approve & Publish
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => decideGig.mutate({ id: g.id, action: "request_changes" })}>
                    Request Changes
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => decideGig.mutate({ id: g.id, action: "hide" })}>
                    Hide
                  </Button>
                  <Button size="sm" variant="destructive" onClick={() => decideGig.mutate({ id: g.id, action: "reject" })}>
                    Reject
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {tab === "applications" && (
        <div className="space-y-3">
          {(applications || []).map((a) => (
            <Card key={a.id}>
              <CardContent className="p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-foreground">
                      {a.student_name} → {a.gig_title}
                    </h3>
                    <p className="text-xs text-muted-foreground">
                      Employer: {a.employer_name} • Admin Decision:{" "}
                      <strong>{a.admin_decision || "pending"}</strong> • Employer Decision:{" "}
                      <strong>{a.employer_decision || "pending"}</strong>
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <MatchScoreBadge score={a.match_score_snapshot} />
                    <ApplicationStatusBadge status={a.status} />
                  </div>
                </div>
                <p className="text-xs text-muted-foreground bg-surface p-2.5 rounded-lg border border-border">
                  <strong>Student Pitch:</strong> {a.pitch_note}
                </p>
                <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                  {a.student && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setInspectedStudent(a.student!)}
                    >
                      Inspect Student Profile
                    </Button>
                  )}
                  {["submitted", "applied", "under_admin_review"].includes(a.status) && (
                    <>
                      <Button size="sm" variant="success" onClick={() => screenApp.mutate({ id: a.id, decision: "shortlist" })}>
                        <CheckCircle2 className="h-3.5 w-3.5" /> Shortlist & Forward to Employer
                      </Button>
                      <Button size="sm" variant="destructive" onClick={() => screenApp.mutate({ id: a.id, decision: "not_shortlist" })}>
                        Not Shortlist
                      </Button>
                    </>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {tab === "deliverables" && (
        <div className="space-y-3">
          {(deliverables || []).length === 0 ? (
            <Card>
              <CardContent className="p-8 text-center text-sm text-muted-foreground">
                No deliverable submissions yet.
              </CardContent>
            </Card>
          ) : (
            (deliverables || []).map((d) => (
              <Card key={d.id}>
                <CardContent className="p-4 space-y-2.5">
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
                    <Badge variant="outline">{d.status}</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">{d.description}</p>
                  <DeliverableViewer files={d.files || []} externalUrls={d.external_urls || []} />
                  {d.status === "under_admin_review" && (
                    <div className="flex flex-wrap gap-2 pt-2 border-t border-border/70">
                      <Button size="sm" variant="success" onClick={() => screenDeliverable.mutate({ id: d.id, decision: "shortlist" })}>
                        Forward Compliant Deliverable
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => screenDeliverable.mutate({ id: d.id, decision: "changes_requested" })}>
                        Request Changes
                      </Button>
                      <Button size="sm" variant="destructive" onClick={() => screenDeliverable.mutate({ id: d.id, decision: "not_shortlist" })}>
                        Reject (Non-Compliant)
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))
          )}
        </div>
      )}

      {tab === "inbox" && <MessagingInbox isAdmin />}
      {inspectedStudent && (
        <StudentProfileModal
          student={inspectedStudent}
          showPrivateContact
          onClose={() => setInspectedStudent(null)}
        />
      )}
    </div>
  );
}
