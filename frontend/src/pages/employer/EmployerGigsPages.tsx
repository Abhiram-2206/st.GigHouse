import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, PlusCircle, Users } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Application, Gig, Proficiency, StudentProfile } from "@/api/types";
import { StudentProfileModal } from "@/components/StudentProfileModal";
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
  SkillSourceBadge,
} from "@/components/StatusBadges";

export function CreateGigPage() {
  const { actorHeaders } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Design");
  const [description, setDescription] = useState("");
  const [deliverables, setDeliverables] = useState("");
  const [budget, setBudget] = useState(500);
  const [duration, setDuration] = useState(3);
  const [hours, setHours] = useState(4);
  const [exp, setExp] = useState<Proficiency>("beginner");
  const [beginner, setBeginner] = useState(true);
  const [skillsText, setSkillsText] = useState("Canva");

  const createGig = useMutation({
    mutationFn: () =>
      apiRequest<Gig>(
        "/gigs",
        {
          method: "POST",
          body: JSON.stringify({
            title,
            category,
            description,
            deliverables,
            budget_inr: Number(budget),
            duration_days: Number(duration),
            required_hours_per_week: Number(hours),
            required_experience: exp,
            is_beginner_friendly: beginner,
            required_skills: skillsText
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean)
              .map((name) => ({ skill_name: name, min_proficiency: exp, is_mandatory: true })),
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["employer-gigs"] });
      qc.invalidateQueries({ queryKey: ["gigs"] });
      navigate("/employer/gigs");
    },
  });

  return (
    <div className="max-w-2xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Create Micro-Gig</h1>
        <p className="text-sm text-muted-foreground">
          Every listing is automatically scanned by rule-based Trust & Fraud-Risk Indicators.
        </p>
      </div>

      <Card>
        <CardContent className="p-6">
          <form
            className="space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              createGig.mutate();
            }}
          >
            <div>
              <Label htmlFor="g-title">Gig Title</Label>
              <Input
                id="g-title"
                required
                minLength={4}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Instagram Story Banner Pack"
              />
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <Label htmlFor="g-cat">Category</Label>
                <Select id="g-cat" value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option>Design</option>
                  <option>Data</option>
                  <option>Content</option>
                  <option>Tech</option>
                  <option>Media</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="g-exp">Required Experience</Label>
                <Select
                  id="g-exp"
                  value={exp}
                  onChange={(e) => setExp(e.target.value as Proficiency)}
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </Select>
              </div>
            </div>
            <div>
              <Label htmlFor="g-desc">Scope Description</Label>
              <Textarea
                id="g-desc"
                required
                minLength={10}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
            <div>
              <Label htmlFor="g-del">Deliverables</Label>
              <Input
                id="g-del"
                required
                minLength={5}
                value={deliverables}
                onChange={(e) => setDeliverables(e.target.value)}
                placeholder="e.g., 2 PNG files + editable Canva link"
              />
            </div>
            <div className="grid sm:grid-cols-3 gap-3">
              <div>
                <Label htmlFor="g-bud">Budget (₹)</Label>
                <Input
                  id="g-bud"
                  type="number"
                  min={50}
                  value={budget}
                  onChange={(e) => setBudget(Number(e.target.value))}
                />
              </div>
              <div>
                <Label htmlFor="g-dur">Duration (days)</Label>
                <Input
                  id="g-dur"
                  type="number"
                  min={1}
                  value={duration}
                  onChange={(e) => setDuration(Number(e.target.value))}
                />
              </div>
              <div>
                <Label htmlFor="g-hrs">Hours / Week</Label>
                <Input
                  id="g-hrs"
                  type="number"
                  min={1}
                  max={60}
                  value={hours}
                  onChange={(e) => setHours(Number(e.target.value))}
                />
              </div>
            </div>
            <div>
              <Label htmlFor="g-sk">Required Skills (comma-separated)</Label>
              <Input
                id="g-sk"
                required
                value={skillsText}
                onChange={(e) => setSkillsText(e.target.value)}
                placeholder="Canva, Copywriting"
              />
            </div>
            <label className="flex items-center gap-2 text-sm text-foreground/85">
              <input
                type="checkbox"
                checked={beginner}
                onChange={(e) => setBeginner(e.target.checked)}
              />
              Mark as Beginner Friendly (no prior work experience required)
            </label>
            {createGig.isError && (
              <Alert variant="destructive">{(createGig.error as Error).message}</Alert>
            )}
            <Button type="submit" disabled={createGig.isPending}>
              {createGig.isPending ? "Publishing..." : "Publish Gig"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

export function ManageGigsPage() {
  const { session, actorHeaders } = useAuth();
  const empId = session?.profileId;
  const qc = useQueryClient();

  const { data: gigs, isLoading } = useQuery({
    queryKey: ["employer-gigs", empId],
    queryFn: () => apiRequest<Gig[]>(`/employers/${empId}/gigs`, {}, actorHeaders),
    enabled: Boolean(empId),
  });

  const toggleStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: "active" | "closed" }) =>
      apiRequest(`/gigs/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }, actorHeaders),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["employer-gigs", empId] }),
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-foreground">Manage Gigs</h1>
        <Link to="/employer/gigs/new">
          <Button>
            <PlusCircle className="h-4 w-4" /> Create Gig
          </Button>
        </Link>
      </div>

      <div className="space-y-3">
        {(gigs || []).map((g) => (
          <Card key={g.id}>
            <CardContent className="p-4 flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-foreground">{g.title}</span>
                  <Badge variant={g.status === "active" ? "success" : "muted"}>{g.status}</Badge>
                  <RiskBadge level={g.risk_level} />
                </div>
                <p className="text-xs text-muted-foreground">
                  {formatINR(g.budget_inr)} • {g.category} • {g.applicant_count ?? 0} applicant(s)
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Link to={`/employer/gigs/${g.id}/applicants`}>
                  <Button size="sm">
                    <Users className="h-3.5 w-3.5" /> View Applicants ({g.applicant_count ?? 0})
                  </Button>
                </Link>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    toggleStatus.mutate({
                      id: g.id,
                      status: g.status === "active" ? "closed" : "active",
                    })
                  }
                >
                  {g.status === "active" ? "Close" : "Reopen"}
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function ApplicantsPage() {
  const { gigId } = useParams();
  const { actorHeaders } = useAuth();
  const qc = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);
  const [inspectedStudent, setInspectedStudent] = useState<StudentProfile | null>(null);

  const { data: applicants, isLoading } = useQuery({
    queryKey: ["gig-applicants", gigId],
    queryFn: () =>
      apiRequest<Application[]>(`/gigs/${gigId}/applicants`, {}, actorHeaders),
  });

  const updateStatus = useMutation({
    mutationFn: ({ appId, status, note }: { appId: number; status: string; note?: string }) =>
      apiRequest(
        `/applications/${appId}/status`,
        { method: "PATCH", body: JSON.stringify({ status, employer_note: note }) },
        actorHeaders
      ),
    onSuccess: (_, vars) => {
      setNotice(
        vars.status === "assigned"
          ? "Candidate assigned! Work assignment & simulated escrow hold created atomically."
          : `Application updated to '${vars.status}'.`
      );
      qc.invalidateQueries({ queryKey: ["gig-applicants", gigId] });
      qc.invalidateQueries({ queryKey: ["employer-dashboard"] });
      qc.invalidateQueries({ queryKey: ["employer-work-payments"] });
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5">
      <Link to="/employer/gigs" className="text-sm text-red-600 dark:text-red-400 hover:underline inline-flex items-center gap-1">
        <ArrowLeft className="h-4 w-4" /> Back to Manage Gigs
      </Link>
      <h1 className="text-2xl font-bold text-foreground">Applicant Management</h1>
      {notice && <Alert variant="success">{notice}</Alert>}
      {updateStatus.isError && (
        <Alert variant="destructive">{(updateStatus.error as Error).message}</Alert>
      )}

      {!applicants || applicants.length === 0 ? (
        <Card>
          <CardContent className="p-10 text-center text-sm text-muted-foreground">
            No applicants for this gig yet.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {applicants.map((a) => (
            <Card key={a.id}>
              <CardHeader className="pb-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">{a.student_name}</CardTitle>
                    <p className="text-xs text-muted-foreground">
                      {a.student?.academic_year} • {a.student?.branch} •{" "}
                      {a.student?.availability_hours_per_week} hrs/wk
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {a.match && <MatchScoreBadge score={a.match.overall_score} />}
                    <ApplicationStatusBadge status={a.status} />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <p className="rounded-lg bg-surface border border-border p-2.5 text-foreground/85">
                  <strong>Pitch:</strong> {a.pitch_note}
                </p>
                {a.student && (
                  <div className="flex flex-wrap gap-1.5">
                    {a.student.skills.map((s) => (
                      <span
                        key={s.id}
                        className="inline-flex items-center gap-1 rounded-full border border-border px-2 py-0.5 bg-card"
                      >
                        {s.name} <SkillSourceBadge source={s.source} />
                      </span>
                    ))}
                  </div>
                )}
                {a.match && (
                  <div className="flex flex-wrap gap-1">
                    {a.match.matched_skills.map((m) => (
                      <Badge key={m} variant="success">
                        <CheckCircle2 className="h-3 w-3" /> Matched: {m}
                      </Badge>
                    ))}
                    {a.match.missing_skills.map((m) => (
                      <Badge key={m} variant="warning">
                        Missing: {m}
                      </Badge>
                    ))}
                  </div>
                )}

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
                  {(a.status === "forwarded_to_employer" || a.status === "employer_approved" || a.status === "shortlisted") && (
                    <>
                      <Button
                        size="sm"
                        variant="success"
                        onClick={() =>
                          updateStatus.mutate({
                            appId: a.id,
                            status: "assigned",
                            note: "Approved & assigned! Simulated escrow hold created.",
                          })
                        }
                      >
                        Approve & Assign ({formatINR(a.gig_budget_inr)})
                      </Button>
                      <Button
                        size="sm"
                        variant="destructive"
                        onClick={() =>
                          updateStatus.mutate({
                            appId: a.id,
                            status: "employer_rejected",
                            note: "Selected another candidate for this gig.",
                          })
                        }
                      >
                        Reject
                      </Button>
                    </>
                  )}
                  {(a.status === "assigned" || a.status === "completed") && (
                    <Link to="/employer/work-payments">
                      <Button size="sm" variant="outline">
                        Manage Work, Escrow & Payment →
                      </Button>
                    </Link>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
      {inspectedStudent && (
        <StudentProfileModal
          student={inspectedStudent}
          showPrivateContact={false}
          onClose={() => setInspectedStudent(null)}
        />
      )}
    </div>
  );
}
