import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Application } from "@/api/types";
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
  Skeleton,
  Textarea,
} from "@/components/ui/primitives";
import {
  ApplicationStatusBadge,
  EscrowStatusBadge,
  MatchScoreBadge,
  PaymentStatusBadge,
  WorkStatusBadge,
} from "@/components/StatusBadges";
import { DeliverableViewer, type DeliverableFileItem } from "@/components/deliverables/DeliverableViewer";

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Failed to read file."));
    reader.readAsDataURL(file);
  });
}

function StructuredSubmissionPanel({
  workId,
  onSuccess,
}: {
  workId: number;
  onSuccess: () => void;
}) {
  const qc = useQueryClient();
  const [description, setDescription] = useState("");
  const [urlsText, setUrlsText] = useState("");
  const [uploadedFiles, setUploadedFiles] = useState<DeliverableFileItem[]>([]);
  const [uploading, setUploading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const { data: history } = useQuery({
    queryKey: ["work-submissions", workId],
    queryFn: () => apiRequest<any[]>(`/work-assignments/${workId}/submissions`),
  });

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErr(null);
    setUploading(true);
    try {
      const b64 = await fileToBase64(file);
      const uploaded = await apiRequest<DeliverableFileItem>("/deliverables/upload", {
        method: "POST",
        body: JSON.stringify({
          file_name: file.name,
          content_base64: b64,
          work_assignment_id: workId,
        }),
      });
      setUploadedFiles((prev) => [...prev, uploaded]);
    } catch (error) {
      setErr((error as Error).message);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const submitMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/work-assignments/${workId}/submissions`, {
        method: "POST",
        body: JSON.stringify({
          description,
          external_urls: urlsText
            .split("\n")
            .map((u) => u.trim())
            .filter(Boolean),
          files: uploadedFiles.map((f) => ({
            file_id: f.file_id,
            file_name: f.file_name,
            size_mb: f.size_mb,
            mime_type: f.mime_type,
            download_url: f.download_url,
          })),
          checklist_completed: ["Required deliverables attached"],
        }),
      }),
    onSuccess: () => {
      setDescription("");
      setUrlsText("");
      setUploadedFiles([]);
      qc.invalidateQueries({ queryKey: ["work-submissions", workId] });
      onSuccess();
    },
  });

  return (
    <div className="space-y-3 pt-2">
      {(history || []).map((h) => (
        <div key={h.id} className="rounded-xl border border-border bg-surface p-3 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold text-xs">
              Submission v{h.version_number} • {h.is_on_time ? "On Time" : "Past Deadline"}
            </span>
            <Badge variant="outline">{h.status}</Badge>
          </div>
          <p className="text-xs text-muted-foreground">{h.description}</p>
          <DeliverableViewer files={h.files || []} externalUrls={h.external_urls || []} />
          {h.admin_note && (
            <p className="text-[11px] text-foreground/80">
              <strong>Admin Screening Note:</strong> {h.admin_note}
            </p>
          )}
          {h.employer_feedback && (
            <p className="text-[11px] text-foreground/80">
              <strong>Employer Feedback:</strong> {h.employer_feedback}
            </p>
          )}
        </div>
      ))}

      <div className="rounded-xl border border-border p-3 space-y-2.5 bg-card">
        <p className="text-xs font-bold text-foreground">Submit Structured Deliverable (Admin Screened First)</p>
        <Textarea
          placeholder="Describe your deliverable (at least 5 characters)..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          className="min-h-[70px]"
        />
        <div>
          <Label className="text-[11px]">External Links (GitHub, Live Site, Reel, YouTube, Drive — one per line)</Label>
          <Textarea
            placeholder="https://github.com/you/repo&#10;https://instagram.com/reel/..."
            value={urlsText}
            onChange={(e) => setUrlsText(e.target.value)}
            className="min-h-[60px]"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-semibold cursor-pointer hover:bg-surface">
            <Upload className="h-3.5 w-3.5 text-red-600" />
            {uploading ? "Uploading..." : "Attach File (PNG/JPG/PDF/DOCX/MP4/ZIP)"}
            <input type="file" className="hidden" onChange={handleFileChange} disabled={uploading} />
          </label>
          {uploadedFiles.map((f, i) => (
            <Badge key={i} variant="success">
              {f.file_name} ({f.size_mb.toFixed(2)} MB)
            </Badge>
          ))}
        </div>
        {err && <Alert variant="destructive">{err}</Alert>}
        {submitMutation.isError && (
          <Alert variant="destructive">{(submitMutation.error as Error).message}</Alert>
        )}
        <Button
          size="sm"
          disabled={
            description.trim().length < 5 ||
            (uploadedFiles.length === 0 && !urlsText.trim()) ||
            submitMutation.isPending
          }
          onClick={() => submitMutation.mutate()}
        >
          {submitMutation.isPending ? "Submitting..." : "Submit Deliverable for Admin Screening"}
        </Button>
      </div>
    </div>
  );
}

export function ApplicationsPage() {
  const { session, actorHeaders } = useAuth();
  const studentId = session?.profileId;
  const qc = useQueryClient();
  const [noteByWork, setNoteByWork] = useState<Record<number, string>>({});
  const [notice, setNotice] = useState<string | null>(null);

  const { data: apps, isLoading } = useQuery({
    queryKey: ["student-applications", studentId],
    queryFn: () =>
      apiRequest<Application[]>(`/students/${studentId}/applications`, {}, actorHeaders),
    enabled: Boolean(studentId),
  });

  const submitWork = useMutation({
    mutationFn: ({ workId, note }: { workId: number; note: string }) =>
      apiRequest(
        `/work-assignments/${workId}`,
        { method: "PATCH", body: JSON.stringify({ status: "submitted", submission_note: note }) },
        actorHeaders
      ),
    onSuccess: () => {
      setNotice("Deliverable submitted! Employer can now review and confirm completion.");
      qc.invalidateQueries({ queryKey: ["student-applications", studentId] });
      qc.invalidateQueries({ queryKey: ["student-dashboard", studentId] });
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Application Tracker</h1>
        <p className="text-sm text-muted-foreground">
          Track selection, deliverables, simulated escrow protection, and payment status in one
          place.
        </p>
      </div>

      {notice && <Alert variant="success">{notice}</Alert>}

      {!apps || apps.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center space-y-3">
            <p className="text-sm text-muted-foreground">You have not applied to any gigs yet.</p>
            <Link to="/student/gigs">
              <Button>Find Beginner Gigs</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {apps.map((a) => {
            const w = a.work_assignment;
            return (
              <Card key={a.id}>
                <CardHeader className="pb-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <CardTitle className="text-base">{a.gig_title}</CardTitle>
                      <p className="text-xs text-muted-foreground">
                        {a.employer_name} • {formatINR(a.gig_budget_inr)} • Applied{" "}
                        {formatDate(a.applied_at)}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <MatchScoreBadge score={a.match_score_snapshot} />
                      <ApplicationStatusBadge status={a.status} />
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {a.admin_review_note && (
                    <div className="rounded-lg bg-surface border border-border p-2.5 text-foreground/85">
                      <strong>Admin Screening Note:</strong> {a.admin_review_note}
                    </div>
                  )}
                  {a.employer_note && (
                    <div className="rounded-lg bg-surface border border-border p-2.5 text-foreground/85">
                      <strong>Employer Note:</strong> {a.employer_note}
                    </div>
                  )}

                  {w && (
                    <div className="rounded-lg border border-border p-3 space-y-2.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <WorkStatusBadge status={w.status} />
                        {w.escrow && <EscrowStatusBadge status={w.escrow.status} />}
                        {w.payment && <PaymentStatusBadge status={w.payment.status} />}
                      </div>

                      <StructuredSubmissionPanel
                        workId={w.id}
                        onSuccess={() => {
                          setNotice("Structured deliverable submitted for Admin compliance screening!");
                          qc.invalidateQueries({ queryKey: ["student-applications", studentId] });
                          qc.invalidateQueries({ queryKey: ["student-dashboard", studentId] });
                        }}
                      />

                      <p className="text-[11px] text-muted-foreground">
                        Escrow release and payment status are controlled exclusively by the
                        backend/employer workflow — students cannot self-release payments.
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
