import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Search } from "lucide-react";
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
  Input,
  Select,
  Skeleton,
} from "@/components/ui/primitives";
import { MatchScoreBadge, RiskBadge, VerificationBadge } from "@/components/StatusBadges";

export function FindGigsPage() {
  const { session } = useAuth();
  const studentId = session?.profileId;

  const [q, setQ] = useState("");
  const [category, setCategory] = useState("all");
  const [experience, setExperience] = useState("all");
  const [beginnerOnly, setBeginnerOnly] = useState(false);
  const [sort, setSort] = useState("best_match");

  const params = new URLSearchParams();
  if (studentId) params.set("student_id", String(studentId));
  if (q.trim()) params.set("q", q.trim());
  if (category !== "all") params.set("category", category);
  if (experience !== "all") params.set("experience", experience);
  if (beginnerOnly) params.set("beginner_only", "true");
  params.set("sort", sort);

  const { data: gigs, isLoading, isError, refetch } = useQuery({
    queryKey: ["gigs", params.toString()],
    queryFn: () => apiRequest<Gig[]>(`/gigs?${params.toString()}`),
  });

  const resetFilters = () => {
    setQ("");
    setCategory("all");
    setExperience("all");
    setBeginnerOnly(false);
    setSort("best_match");
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Find Gigs</h1>
        <p className="text-sm text-muted-foreground">
          Explainable recommendations powered by hybrid matching (`all-MiniLM-L6-v2` + skills +
          availability + experience).
        </p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4 grid sm:grid-cols-2 lg:grid-cols-6 gap-3 items-center">
          <div className="relative lg:col-span-2">
            <Search className="h-4 w-4 text-muted-foreground/70 absolute left-3 top-2.5" />
            <Input
              className="pl-9"
              placeholder="Search title, skill, category..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <Select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="all">All Categories</option>
            <option value="Design">Design</option>
            <option value="Data">Data</option>
            <option value="Content">Content</option>
            <option value="Tech">Tech</option>
            <option value="Media">Media</option>
          </Select>
          <Select value={experience} onChange={(e) => setExperience(e.target.value)}>
            <option value="all">All Levels</option>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </Select>
          <Select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="best_match">Sort: Best Match</option>
            <option value="highest_pay">Sort: Highest Pay</option>
            <option value="newest">Sort: Newest</option>
          </Select>
          <label className="flex items-center gap-2 text-xs font-medium text-foreground/85 cursor-pointer">
            <input
              type="checkbox"
              checked={beginnerOnly}
              onChange={(e) => setBeginnerOnly(e.target.checked)}
              className="rounded border-slate-300 text-red-600 dark:text-red-400"
            />
            Beginner Friendly
          </label>
        </CardContent>
      </Card>

      {isLoading && (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <Skeleton className="h-56" />
          <Skeleton className="h-56" />
          <Skeleton className="h-56" />
        </div>
      )}

      {isError && (
        <Alert variant="destructive" className="flex items-center justify-between">
          <span>Unable to fetch gigs. The matching model may be warming up.</span>
          <Button size="sm" variant="outline" onClick={() => refetch()}>
            Retry
          </Button>
        </Alert>
      )}

      {gigs && gigs.length === 0 && (
        <Card>
          <CardContent className="p-10 text-center space-y-3">
            <p className="text-sm text-muted-foreground">No gigs match your current filters.</p>
            <Button variant="outline" onClick={resetFilters}>
              Reset Filters
            </Button>
          </CardContent>
        </Card>
      )}

      {gigs && gigs.length > 0 && (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {gigs.map((gig) => (
            <Card key={gig.id} className="flex flex-col hover:border-red-500/50 transition-colors">
              <CardHeader className="pb-2">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                  {gig.match && <MatchScoreBadge score={gig.match.overall_score} />}
                  <RiskBadge level={gig.risk_level} />
                </div>
                <CardTitle className="text-base">{gig.title}</CardTitle>
                <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
                  <span>{gig.employer.organization_name}</span>
                  <VerificationBadge status={gig.employer.verification_status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-3 mt-auto">
                <p className="text-xs text-muted-foreground line-clamp-2">{gig.description}</p>
                <div className="flex items-center justify-between text-xs pt-1 border-t border-border/70">
                  <span className="text-lg font-bold text-foreground tabular-nums">
                    {formatINR(gig.budget_inr)}
                  </span>
                  <span className="text-muted-foreground">
                    {gig.duration_days} days • {gig.required_hours_per_week}h/wk
                  </span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {gig.is_beginner_friendly && <Badge variant="info">Beginner Friendly</Badge>}
                  <Badge variant="outline">{gig.category}</Badge>
                  {gig.match?.matched_skills.slice(0, 2).map((s) => (
                    <Badge key={s} variant="success">
                      <CheckCircle2 className="h-3 w-3" /> {s}
                    </Badge>
                  ))}
                  {gig.match?.missing_skills.slice(0, 1).map((s) => (
                    <Badge key={s} variant="warning">
                      Gap: {s}
                    </Badge>
                  ))}
                </div>
                <Link to={`/student/gigs/${gig.id}`} className="block pt-1">
                  <Button variant={gig.already_applied ? "outline" : "default"} className="w-full">
                    {gig.already_applied ? "Applied • View Details" : "View Details & Match"}
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
