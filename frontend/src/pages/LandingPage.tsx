import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  IndianRupee,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
  TrendingUp,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { BrandLogo } from "@/components/BrandLogo";
import { Badge, Button, Card, CardContent } from "@/components/ui/primitives";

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
    <div className="min-h-screen bg-background text-foreground flex flex-col overflow-x-hidden">
      {/* Top Nav */}
      <header className="sticky top-0 z-20 h-16 border-b border-border/80 bg-card/85 backdrop-blur-md px-4 sm:px-8 flex items-center justify-between">
        <Link to="/" className="hover:opacity-90 transition-opacity">
          <BrandLogo size="md" />
        </Link>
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

      {/* Graphical Split Hero */}
      <section className="relative max-w-6xl mx-auto px-4 sm:px-8 pt-14 pb-16 w-full">
        {/* Subtle ambient crimson glow */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 right-0 h-80 w-80 rounded-full bg-red-600/10 dark:bg-red-600/15 blur-3xl"
        />

        <div className="grid lg:grid-cols-12 gap-10 items-center relative">
          {/* Left Copy */}
          <div className="lg:col-span-7">
            <Badge variant="default" className="mb-4">
              <Sparkles className="h-3 w-3" /> Built for First-Year Students
            </Badge>
            <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight leading-[1.06]">
              Turn what you know into{" "}
              <span className="text-[#B11226] dark:text-red-500">your first ₹500.</span>
            </h1>
            <p className="mt-5 text-base sm:text-lg text-muted-foreground max-w-xl leading-relaxed">
              Your skills deserve an opportunity. Discover beginner-friendly micro-gigs, showcase
              verified abilities beyond a resume, spot red flags before you apply, and track every
              rupee with protected escrow.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register">
                <Button size="lg" className="shadow-md shadow-red-600/20">
                  Start Earning Now <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/login">
                <Button variant="outline" size="lg">
                  Sign In
                </Button>
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-6 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1.5 font-medium">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Admin-screened listings
              </span>
              <span className="inline-flex items-center gap-1.5 font-medium">
                <ShieldCheck className="h-4 w-4 text-[#B11226] dark:text-red-400" /> Protected escrow
              </span>
              <span className="inline-flex items-center gap-1.5 font-medium">
                <Award className="h-4 w-4 text-amber-600" /> Skill-first matching
              </span>
            </div>
          </div>

          {/* Right Graphical Product Preview */}
          <div className="lg:col-span-5 relative">
            <Card className="relative overflow-hidden border-border/80 shadow-2xl shadow-black/5 dark:shadow-black/40 rounded-3xl">
              <div className="h-1.5 w-full bg-gradient-to-r from-[#B11226] via-red-500 to-rose-400" />
              <CardContent className="p-6 space-y-5">
                {/* Simulated Milestone Graphic */}
                <div className="rounded-2xl bg-surface p-4 border border-border/70 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
                      Your Earning Journey
                    </span>
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-600">
                      <TrendingUp className="h-3.5 w-3.5" /> On Track
                    </span>
                  </div>
                  <div className="flex items-baseline justify-between">
                    <span className="text-3xl font-extrabold tabular-nums">₹500</span>
                    <span className="text-xs font-medium text-muted-foreground">
                      Next milestone: ₹1,000
                    </span>
                  </div>
                  <div className="h-2.5 w-full rounded-full bg-muted overflow-hidden">
                    <div className="h-full w-1/2 rounded-full bg-gradient-to-r from-[#B11226] to-red-500" />
                  </div>
                </div>

                {/* Simulated Match Card */}
                <div className="rounded-2xl border border-border/80 bg-card p-4 space-y-3 shadow-sm">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="default">Fit: 92/100</Badge>
                    <Badge variant="success">Low Risk</Badge>
                  </div>
                  <div>
                    <p className="font-bold text-sm text-foreground">Event Poster Micro-Gig</p>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      CampusClub Media • Verified Org
                    </p>
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-border/70">
                    <span className="text-lg font-extrabold tabular-nums">₹500</span>
                    <div className="flex gap-1.5">
                      <Badge variant="success">Canva</Badge>
                      <Badge variant="info">Beginner</Badge>
                    </div>
                  </div>
                </div>

                {/* Quick Journey Steps */}
                <div className="grid grid-cols-3 gap-2 text-center">
                  {[
                    { step: "1", label: "Add Skills" },
                    { step: "2", label: "Get Matched" },
                    { step: "3", label: "Earn ₹500+" },
                  ].map((s) => (
                    <div
                      key={s.step}
                      className="rounded-xl bg-surface/80 border border-border/60 py-2.5 px-2"
                    >
                      <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#B11226] text-white text-[10px] font-bold">
                        {s.step}
                      </span>
                      <p className="text-[11px] font-semibold text-foreground mt-1">{s.label}</p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Feature Highlights Grid */}
        <div className="mt-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              icon: Target,
              title: "Smart Match Fit (0–100)",
              desc: "See how well each gig fits your skills, weekly availability, and experience level.",
            },
            {
              icon: Award,
              title: "Proof-of-Skill Passport",
              desc: "Highlight practical microtasks and academic projects even with zero prior job history.",
            },
            {
              icon: ShieldCheck,
              title: "Trust & Safety Signals",
              desc: "Clear warnings flag upfront fees, missing details, or unsafe requests before you apply.",
            },
            {
              icon: IndianRupee,
              title: "Protected Escrow",
              desc: "Transparent milestone tracking keeps your ₹500 earning journey clear from apply to payout.",
            },
          ].map(({ icon: Icon, title, desc }) => (
            <Card
              key={title}
              className="group hover:border-[#B11226]/50 hover:shadow-md transition-all duration-200 rounded-2xl"
            >
              <CardContent className="p-5 space-y-3">
                <div className="h-11 w-11 rounded-2xl bg-[#B11226]/10 dark:bg-red-500/15 text-[#B11226] dark:text-red-400 flex items-center justify-center group-hover:scale-105 transition-transform">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-bold text-sm text-foreground">{title}</h3>
                <p className="text-xs text-muted-foreground leading-relaxed">{desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <footer className="mt-auto border-t border-border bg-card/60 px-4 sm:px-8 py-5">
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground">
          <BrandLogo size="sm" />
          <span>Demo marketplace environment — no real payments are processed.</span>
        </div>
      </footer>
    </div>
  );
}
