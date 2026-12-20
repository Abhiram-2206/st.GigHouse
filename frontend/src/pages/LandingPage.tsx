import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  IndianRupee,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { Alert, Badge, Button, Card, CardContent } from "@/components/ui/primitives";

export function LandingPage() {
  const { session } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const dashboardPath =
    session?.role === "admin"
      ? "/admin/reviews"
      : session?.role === "employer"
        ? "/employer/dashboard"
        : "/student/dashboard";

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      {/* Top Nav */}
      <header className="sticky top-0 z-20 h-16 border-b border-border bg-card/90 backdrop-blur px-4 sm:px-8 flex items-center justify-between">
        <div className="flex items-center gap-2 font-extrabold text-xl tracking-tight">
          <span className="h-9 w-9 rounded-xl bg-red-600 text-white flex items-center justify-center shadow-sm">
            <Sparkles className="h-4 w-4" />
          </span>
          <span>
            st.<span className="text-red-600">GigHouse</span>
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="icon" aria-label="Toggle theme" onClick={toggleTheme}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
          {session ? (
            <Link to={dashboardPath}>
              <Button size="sm">
                Go to Dashboard <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          ) : (
            <>
              <Link to="/login">
                <Button variant="outline" size="sm">
                  Sign In
                </Button>
              </Link>
              <Link to="/register">
                <Button size="sm">Get Started</Button>
              </Link>
            </>
          )}
        </div>
      </header>

      {/* Bold Student-First Hero */}
      <section className="max-w-6xl mx-auto px-4 sm:px-8 pt-16 pb-12 w-full">
        <div className="max-w-3xl">
          <Badge variant="default" className="mb-4">
            <Sparkles className="h-3 w-3" /> st. GIGS Challenge • Built for First-Year Students
          </Badge>
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight leading-[1.08]">
            Turn what you know into{" "}
            <span className="text-red-600">your first ₹500.</span>
          </h1>
          <p className="mt-5 text-base sm:text-lg text-muted-foreground max-w-2xl leading-relaxed">
            Your skills deserve an opportunity. Discover beginner-friendly micro-gigs, verify your
            abilities beyond a resume, spot red flags before you apply, and track every rupee with
            simulated escrow transparency.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/register">
              <Button size="lg">
                Start Earning Now <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="outline" size="lg">
                Sign In to Demo Accounts
              </Button>
            </Link>
          </div>
        </div>

        {/* Highlights Grid */}
        <div className="mt-14 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              icon: Target,
              title: "AI Match Fit (0–100)",
              desc: "Powered by Sentence Transformers (all-MiniLM-L6-v2), exact skill coverage, availability & experience.",
            },
            {
              icon: Award,
              title: "Proof-of-Skill Passport",
              desc: "Show self-reported vs. assessed skills and real academic projects without prior work history.",
            },
            {
              icon: ShieldCheck,
              title: "Trust & Risk Signals",
              desc: "Rule-based fraud-risk indicators warn you about upfront fees or unsafe payment requests.",
            },
            {
              icon: IndianRupee,
              title: "Simulated Escrow",
              desc: "Backend-controlled escrow protection & audit logs keep students in control of their ₹500 goal.",
            },
          ].map(({ icon: Icon, title, desc }) => (
            <Card key={title} className="hover:border-red-500/50 transition-colors">
              <CardContent className="p-5 space-y-2.5">
                <div className="h-10 w-10 rounded-xl bg-red-600/10 text-red-600 flex items-center justify-center">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-bold text-sm text-foreground">{title}</h3>
                <p className="text-xs text-muted-foreground leading-relaxed">{desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        <Alert variant="warning" className="mt-10">
          <strong>Prototype Transparency Notice:</strong> Authentication uses real scrypt password
          hashing and signed HS256 JWT tokens. All demo employers, verifications, Proof-of-Skill
          assessments, escrow holds, and payments are <strong>simulated</strong> — no real money,
          bank credentials, UPI PINs, or OTPs are collected.
        </Alert>
      </section>
    </div>
  );
}
