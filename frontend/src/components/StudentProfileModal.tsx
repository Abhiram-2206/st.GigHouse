import { ExternalLink, Mail, Phone, UserCheck, X } from "lucide-react";
import type { StudentProfile } from "@/api/types";
import { Badge, Progress } from "@/components/ui/primitives";
import { SkillSourceBadge } from "@/components/StatusBadges";

export function StudentProfileModal({
  student,
  showPrivateContact = false,
  onClose,
}: {
  student: StudentProfile;
  showPrivateContact?: boolean;
  onClose: () => void;
}) {
  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-2xl max-h-[88vh] overflow-y-auto rounded-2xl border border-border bg-card text-foreground shadow-xl p-6 space-y-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-11 w-11 rounded-xl bg-red-600/10 text-red-600 flex items-center justify-center shrink-0">
              <UserCheck className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-foreground">{student.full_name}</h2>
              <p className="text-xs text-muted-foreground">
                {student.academic_year} • {student.branch} •{" "}
                <span className="capitalize">{student.experience_level}</span> •{" "}
                {student.availability_hours_per_week} hrs/week
              </p>
            </div>
          </div>
          <button
            aria-label="Close student profile"
            onClick={onClose}
            className="rounded-lg p-1.5 hover:bg-muted text-muted-foreground"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Completeness */}
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs">
            <span className="font-semibold text-foreground">Skill Passport Completeness</span>
            <span className="font-bold text-red-600 tabular-nums">{student.completeness_pct}%</span>
          </div>
          <Progress value={student.completeness_pct} />
        </div>

        {/* Contact Info (Private — shown strictly to Admin) */}
        {showPrivateContact && (
          <div className="rounded-xl border border-border bg-surface p-3 flex flex-wrap gap-4 text-xs">
            <span className="inline-flex items-center gap-1.5 text-foreground">
              <Mail className="h-3.5 w-3.5 text-red-600" /> {student.email}
            </span>
            <span className="inline-flex items-center gap-1.5 text-foreground">
              <Phone className="h-3.5 w-3.5 text-red-600" />{" "}
              {student.phone_number
                ? `${student.country_code || "+91"} ${student.phone_number}`
                : "Not provided"}
            </span>
          </div>
        )}

        {/* Bio */}
        <div className="space-y-1">
          <h3 className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Bio</h3>
          <p className="text-sm text-foreground/90 leading-relaxed">
            {student.bio || "No bio added yet."}
          </p>
        </div>

        {/* Skills */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase tracking-wide text-muted-foreground">
            Skills ({student.skills.length})
          </h3>
          {student.skills.length === 0 ? (
            <p className="text-xs text-muted-foreground">No skills listed.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {student.skills.map((s) => (
                <div
                  key={s.id}
                  className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs"
                >
                  <span className="font-semibold text-foreground">{s.name}</span>
                  <span className="capitalize text-muted-foreground">({s.proficiency})</span>
                  <SkillSourceBadge source={s.source} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Projects */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase tracking-wide text-muted-foreground">
            Academic & Personal Projects ({student.projects.length})
          </h3>
          {student.projects.length === 0 ? (
            <p className="text-xs text-muted-foreground">No projects listed.</p>
          ) : (
            <div className="space-y-2.5">
              {student.projects.map((p) => (
                <div key={p.id} className="rounded-xl border border-border bg-surface p-3 space-y-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-semibold text-foreground">{p.title}</p>
                    {p.project_url && (
                      <a
                        href={p.project_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs font-semibold text-red-600 hover:underline inline-flex items-center gap-1 shrink-0"
                      >
                        Open <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">{p.description}</p>
                  {p.skills_used.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-1">
                      {p.skills_used.map((sk) => (
                        <Badge key={sk} variant="outline">
                          {sk}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
