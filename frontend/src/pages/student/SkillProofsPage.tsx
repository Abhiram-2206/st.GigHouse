import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, CheckCircle2, Clock } from "lucide-react";
import { apiRequest } from "@/api/client";
import type { SkillProofAssessment } from "@/api/types";
import { useAuth } from "@/context/AuthContext";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Skeleton,
} from "@/components/ui/primitives";

interface SubmissionResult {
  submission_id: number;
  assessment_id: number;
  score_pct: number;
  passed: boolean;
  skill_upgraded_to: string | null;
  badge_label: string;
  feedback: string;
}

export function SkillProofsPage() {
  const { session, actorHeaders } = useAuth();
  const qc = useQueryClient();
  const [active, setActive] = useState<SkillProofAssessment | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<SubmissionResult | null>(null);

  const { data: proofs, isLoading } = useQuery({
    queryKey: ["skill-proofs"],
    queryFn: () => apiRequest<SkillProofAssessment[]>("/skill-proofs"),
  });

  const { data: attempts } = useQuery({
    queryKey: ["student-skill-proofs", session?.profileId],
    queryFn: () =>
      apiRequest<{ id: number; assessment_id: number; score_pct: number; passed: boolean }[]>(
        `/students/${session?.profileId}/skill-proofs`
      ),
    enabled: Boolean(session?.profileId),
  });

  const submitMutation = useMutation({
    mutationFn: (assessmentId: number) =>
      apiRequest<SubmissionResult>(
        `/skill-proofs/${assessmentId}/submit`,
        { method: "POST", body: JSON.stringify({ answers }) },
        actorHeaders
      ),
    onSuccess: (data) => {
      setResult(data);
      qc.invalidateQueries({ queryKey: ["student-skill-proofs", session?.profileId] });
      qc.invalidateQueries({ queryKey: ["student", session?.profileId] });
    },
  });

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  const passedIds = new Set((attempts || []).filter((a) => a.passed).map((a) => a.assessment_id));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Proof-of-Skill Microtasks</h1>
        <p className="text-sm text-muted-foreground">
          Short practical assessments that upgrade a skill to <strong>Assessed (Demo)</strong> on
          your Skill Passport.
        </p>
      </div>

      <Alert variant="info">
        All quizzes are <strong>Platform Demo Assessments</strong> (pass threshold: 70%). Answers
        are graded server-side in MySQL — answer keys are never sent to the browser.
      </Alert>

      {result && (
        <Alert variant={result.passed ? "success" : "warning"}>
          <strong>{result.passed ? "Assessment Passed!" : "Keep Practicing:"}</strong>{" "}
          {result.feedback}
        </Alert>
      )}

      {!active && (
        <div className="grid md:grid-cols-3 gap-4">
          {(proofs || []).map((p) => {
            const passed = passedIds.has(p.id);
            return (
              <Card key={p.id} className="flex flex-col">
                <CardHeader>
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <Badge variant={passed ? "success" : "outline"}>
                      {passed ? (
                        <>
                          <CheckCircle2 className="h-3 w-3" /> Passed (Demo)
                        </>
                      ) : (
                        <>
                          <Award className="h-3 w-3" /> {p.skill_name}
                        </>
                      )}
                    </Badge>
                    <span className="text-xs text-muted-foreground inline-flex items-center gap-1">
                      <Clock className="h-3 w-3" /> {p.duration_minutes}m
                    </span>
                  </div>
                  <CardTitle className="text-base">{p.title}</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 mt-auto">
                  <p className="text-xs text-muted-foreground">{p.description}</p>
                  <Button
                    className="w-full"
                    variant={passed ? "outline" : "default"}
                    onClick={() => {
                      setActive(p);
                      setAnswers({});
                      setResult(null);
                    }}
                  >
                    {passed ? "Retake Microtask" : "Start Microtask"}
                  </Button>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {active && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>{active.title}</CardTitle>
              <p className="text-xs text-muted-foreground">
                {active.questions.length} questions • Pass threshold: {active.pass_threshold_pct}%
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => setActive(null)}>
              Back to List
            </Button>
          </CardHeader>
          <CardContent className="space-y-5">
            {active.questions.map((q, idx) => (
              <div key={q.id} className="space-y-2">
                <p className="text-sm font-medium text-foreground">
                  {idx + 1}. {q.prompt}
                </p>
                <div className="grid sm:grid-cols-2 gap-2">
                  {q.options.map((opt) => (
                    <label
                      key={opt}
                      className={`flex items-center gap-2 rounded-lg border p-2.5 text-xs cursor-pointer transition-colors ${
                        answers[q.id] === opt
                          ? "border-red-600 bg-red-50 text-red-900 dark:bg-red-950/50 dark:text-red-100"
                          : "border-border hover:bg-surface"
                      }`}
                    >
                      <input
                        type="radio"
                        name={q.id}
                        checked={answers[q.id] === opt}
                        onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                      />
                      {opt}
                    </label>
                  ))}
                </div>
              </div>
            ))}
            <Button
              disabled={
                Object.keys(answers).length < active.questions.length || submitMutation.isPending
              }
              onClick={() => submitMutation.mutate(active.id)}
            >
              {submitMutation.isPending ? "Grading..." : "Submit Assessment"}
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
