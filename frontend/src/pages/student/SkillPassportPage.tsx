import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, Plus, Trash2 } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { Proficiency, StudentProfile } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import {
  Alert,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Progress,
  Select,
  Skeleton,
  Textarea,
} from "@/components/ui/primitives";
import { SkillSourceBadge } from "@/components/StatusBadges";

export function SkillPassportPage() {
  const { session, actorHeaders } = useAuth();
  const studentId = session?.profileId;
  const qc = useQueryClient();

  const { data: student, isLoading } = useQuery({
    queryKey: ["student", studentId],
    queryFn: () => apiRequest<StudentProfile>(`/students/${studentId}`),
    enabled: Boolean(studentId),
  });

  const [bio, setBio] = useState("");
  const [expLevel, setExpLevel] = useState<Proficiency>("beginner");
  const [hours, setHours] = useState(6);
  const [goal, setGoal] = useState(500);
  const [countryCode, setCountryCode] = useState("+91");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [skillName, setSkillName] = useState("");
  const [skillProf, setSkillProf] = useState<Proficiency>("beginner");
  const [projTitle, setProjTitle] = useState("");
  const [projDesc, setProjDesc] = useState("");
  const [projSkills, setProjSkills] = useState("");
  const [projUrl, setProjUrl] = useState("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (student) {
      setBio(student.bio || "");
      setExpLevel(student.experience_level);
      setHours(student.availability_hours_per_week);
      setGoal(student.earning_goal_inr);
      setCountryCode(student.country_code || "+91");
      setPhoneNumber(student.phone_number || "");
    }
  }, [student]);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["student", studentId] });
    qc.invalidateQueries({ queryKey: ["student-dashboard", studentId] });
    qc.invalidateQueries({ queryKey: ["gigs"] });
  };

  const saveProfile = useMutation({
    mutationFn: () =>
      apiRequest(
        `/students/${studentId}`,
        {
          method: "PUT",
          body: JSON.stringify({
            bio,
            experience_level: expLevel,
            availability_hours_per_week: Number(hours),
            earning_goal_inr: Number(goal),
            country_code: countryCode,
            phone_number: phoneNumber,
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setSavedMsg("Skill Passport saved. AI recommendations will reflect your updates.");
      refresh();
    },
  });

  const addSkill = useMutation({
    mutationFn: () =>
      apiRequest(
        `/students/${studentId}/skills`,
        {
          method: "POST",
          body: JSON.stringify({ skill_name: skillName, proficiency: skillProf }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setSkillName("");
      refresh();
    },
  });

  const removeSkill = useMutation({
    mutationFn: (id: number) =>
      apiRequest(`/students/${studentId}/skills/${id}`, { method: "DELETE" }, actorHeaders),
    onSuccess: refresh,
  });

  const addProject = useMutation({
    mutationFn: () =>
      apiRequest(
        `/students/${studentId}/projects`,
        {
          method: "POST",
          body: JSON.stringify({
            title: projTitle,
            description: projDesc,
            skills_used: projSkills
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
            project_url: projUrl.trim() || null,
          }),
        },
        actorHeaders
      ),
    onSuccess: () => {
      setProjTitle("");
      setProjDesc("");
      setProjSkills("");
      setProjUrl("");
      refresh();
    },
  });

  const deleteProject = useMutation({
    mutationFn: (id: number) =>
      apiRequest(`/students/${studentId}/projects/${id}`, { method: "DELETE" }, actorHeaders),
    onSuccess: refresh,
  });

  if (isLoading || !student) return <Skeleton className="h-96 w-full" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">AI Skill Passport</h1>
          <p className="text-sm text-muted-foreground">
            Demonstrate your abilities beyond a traditional resume — distinguish self-reported vs.
            assessed skills.
          </p>
        </div>
        <Link to="/student/skill-proofs">
          <Button variant="outline">
            <Award className="h-4 w-4" /> Take Proof-of-Skill Quiz
          </Button>
        </Link>
      </div>

      <Card>
        <CardContent className="p-4 flex items-center gap-4">
          <div className="flex-1">
            <div className="flex justify-between text-xs mb-1.5">
              <span className="font-medium text-foreground/85">Passport Completeness</span>
              <span className="font-bold text-red-600 dark:text-red-400 tabular-nums">
                {student.completeness_pct}%
              </span>
            </div>
            <Progress value={student.completeness_pct} />
          </div>
        </CardContent>
      </Card>

      {savedMsg && <Alert variant="success">{savedMsg}</Alert>}

      {/* Profile Form */}
      <Card>
        <CardHeader>
          <CardTitle>Profile, Availability & Goal</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <Label htmlFor="exp">Experience Level</Label>
              <Select
                id="exp"
                value={expLevel}
                onChange={(e) => setExpLevel(e.target.value as Proficiency)}
              >
                <option value="beginner">Beginner (0 exp)</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
            </div>
            <div>
              <Label htmlFor="hours">Availability (hrs/week)</Label>
              <Input
                id="hours"
                type="number"
                min={1}
                max={60}
                value={hours}
                onChange={(e) => setHours(Number(e.target.value))}
              />
            </div>
            <div>
              <Label htmlFor="goal">Target Earning Goal (₹)</Label>
              <Input
                id="goal"
                type="number"
                min={100}
                value={goal}
                onChange={(e) => setGoal(Number(e.target.value))}
              />
            </div>
          </div>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <Label htmlFor="cc">Country Code</Label>
              <Input
                id="cc"
                value={countryCode}
                onChange={(e) => setCountryCode(e.target.value)}
                placeholder="+91"
              />
            </div>
            <div className="sm:col-span-2">
              <Label htmlFor="phone">Phone Number (Private profile field)</Label>
              <Input
                id="phone"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="10-digit number (never exposed publicly)"
              />
              <p className="text-[11px] text-muted-foreground mt-1">
                Used only for authorized contact workflows. No UPI PIN, OTP, or bank credentials
                are ever collected.
              </p>
            </div>
          </div>
          {saveProfile.isError && (
            <Alert variant="destructive">{(saveProfile.error as Error).message}</Alert>
          )}
          <div>
            <Label htmlFor="bio">Short Bio (used by semantic matching)</Label>
            <Textarea id="bio" value={bio} onChange={(e) => setBio(e.target.value)} />
          </div>
          <Button onClick={() => saveProfile.mutate()} disabled={saveProfile.isPending}>
            {saveProfile.isPending ? "Saving..." : "Save Profile Changes"}
          </Button>
        </CardContent>
      </Card>

      {/* Skills */}
      <Card>
        <CardHeader>
          <CardTitle>Skills</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {student.skills.length === 0 && (
              <p className="text-sm text-muted-foreground">Add your first skill to improve AI matches.</p>
            )}
            {student.skills.map((s) => (
              <div
                key={s.id}
                className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs"
              >
                <span className="font-semibold text-foreground">{s.name}</span>
                <span className="capitalize text-muted-foreground">({s.proficiency})</span>
                <SkillSourceBadge source={s.source} />
                <button
                  aria-label={`Remove ${s.name}`}
                  className="text-muted-foreground/70 hover:text-red-600"
                  onClick={() => removeSkill.mutate(s.id)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
          <form
            className="flex flex-wrap items-end gap-2 pt-2 border-t border-border/70"
            onSubmit={(e) => {
              e.preventDefault();
              if (skillName.trim()) addSkill.mutate();
            }}
          >
            <div className="flex-1 min-w-[180px]">
              <Label htmlFor="add-skill">Add Skill</Label>
              <Input
                id="add-skill"
                placeholder="e.g., Copywriting, Python, Canva"
                value={skillName}
                onChange={(e) => setSkillName(e.target.value)}
              />
            </div>
            <div className="w-40">
              <Label htmlFor="add-prof">Proficiency</Label>
              <Select
                id="add-prof"
                value={skillProf}
                onChange={(e) => setSkillProf(e.target.value as Proficiency)}
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
            </div>
            <Button type="submit" disabled={addSkill.isPending}>
              <Plus className="h-4 w-4" /> Add Skill
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Projects */}
      <Card>
        <CardHeader>
          <CardTitle>Academic & Personal Projects</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {student.projects.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No projects yet. Even a simple class assignment or club poster counts!
            </p>
          ) : (
            <div className="space-y-3">
              {student.projects.map((p) => (
                <div
                  key={p.id}
                  className="rounded-lg border border-border p-3 flex items-start justify-between gap-3"
                >
                  <div>
                    <p className="text-sm font-semibold text-foreground">{p.title}</p>
                    <p className="text-xs text-muted-foreground mt-0.5">{p.description}</p>
                    {p.project_url && (
                      <a
                        href={p.project_url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs text-red-600 dark:text-red-400 hover:underline mt-1 inline-block"
                      >
                        View project link ↗
                      </a>
                    )}
                  </div>
                  <button
                    aria-label={`Delete ${p.title}`}
                    className="text-muted-foreground/70 hover:text-red-600"
                    onClick={() => deleteProject.mutate(p.id)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          )}

          <form
            className="space-y-3 pt-3 border-t border-border/70"
            onSubmit={(e) => {
              e.preventDefault();
              addProject.mutate();
            }}
          >
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <Label htmlFor="p-title">Project Title</Label>
                <Input
                  id="p-title"
                  required
                  value={projTitle}
                  onChange={(e) => setProjTitle(e.target.value)}
                  placeholder="e.g., College Fest Poster"
                />
              </div>
              <div>
                <Label htmlFor="p-skills">Skills Used (comma-separated)</Label>
                <Input
                  id="p-skills"
                  value={projSkills}
                  onChange={(e) => setProjSkills(e.target.value)}
                  placeholder="Canva, Layout"
                />
              </div>
            </div>
            <div>
              <Label htmlFor="p-desc">Description</Label>
              <Input
                id="p-desc"
                required
                minLength={5}
                value={projDesc}
                onChange={(e) => setProjDesc(e.target.value)}
                placeholder="Brief summary of what you built or designed"
              />
            </div>
            <div>
              <Label htmlFor="p-url">Optional Link (https://...)</Label>
              <Input
                id="p-url"
                value={projUrl}
                onChange={(e) => setProjUrl(e.target.value)}
                placeholder="https://..."
              />
            </div>
            {addProject.isError && (
              <Alert variant="destructive">{(addProject.error as Error).message}</Alert>
            )}
            <Button type="submit" variant="outline" disabled={addProject.isPending}>
              <Plus className="h-4 w-4" /> Add Project
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
