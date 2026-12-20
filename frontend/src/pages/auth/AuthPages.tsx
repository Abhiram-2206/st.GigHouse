import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import {
  ArrowRight,
  KeyRound,
  MailCheck,
  Moon,
  ShieldAlert,
  Sparkles,
  Sun,
} from "lucide-react";
import { apiRequest } from "@/api/client";
import { useAuth, type AuthUser } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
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
} from "@/components/ui/primitives";

function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  const { theme, toggleTheme } = useTheme();
  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <header className="h-16 border-b border-border bg-card px-4 sm:px-8 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-extrabold text-lg tracking-tight">
          <span className="h-8 w-8 rounded-xl bg-red-600 text-white flex items-center justify-center shadow-sm">
            <Sparkles className="h-4 w-4" />
          </span>
          <span>
            st.<span className="text-red-600">GigHouse</span>
          </span>
        </Link>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="icon" aria-label="Toggle theme" onClick={toggleTheme}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
          <Link to="/login">
            <Button variant="ghost" size="sm">
              Sign In
            </Button>
          </Link>
          <Link to="/register">
            <Button size="sm">Join Free</Button>
          </Link>
        </div>
      </header>
      <main className="flex-1 flex items-center justify-center p-4">
        <Card className="w-full max-w-md border-border">
          <CardHeader className="text-center pb-4">
            <div className="mx-auto mb-2 h-11 w-11 rounded-2xl bg-red-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <CardTitle className="text-2xl">{title}</CardTitle>
            <p className="text-xs text-muted-foreground">{subtitle}</p>
          </CardHeader>
          <CardContent>{children}</CardContent>
        </Card>
      </main>
    </div>
  );
}

function redirectByRole(role: string, navigate: (p: string) => void) {
  if (role === "admin") navigate("/admin/reviews");
  else if (role === "employer") navigate("/employer/dashboard");
  else navigate("/student/dashboard");
}

export function LoginPage() {
  const { setAuthToken } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const loginMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ access_token: string; user: AuthUser }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }),
    onSuccess: (data) => {
      setAuthToken(data.access_token, data.user);
      redirectByRole(data.user.role, navigate);
    },
  });

  const fillDemo = (demoEmail: string) => {
    setEmail(demoEmail);
    setPassword("GigHouse@123");
  };

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Sign in to your st.GigHouse account with your email and password."
    >
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          loginMutation.mutate();
        }}
      >
        <div className="space-y-1">
          <Label htmlFor="login-email">Email</Label>
          <Input
            id="login-email"
            type="email"
            required
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <Label htmlFor="login-pw">Password</Label>
            <Link to="/forgot-password" className="text-xs font-medium text-red-600 hover:underline">
              Forgot password?
            </Link>
          </div>
          <Input
            id="login-pw"
            type="password"
            required
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        {loginMutation.isError && (
          <Alert variant="destructive">{(loginMutation.error as Error).message}</Alert>
        )}
        <Button type="submit" className="w-full" size="lg" disabled={loginMutation.isPending}>
          {loginMutation.isPending ? "Signing in..." : "Sign In"}
          <ArrowRight className="h-4 w-4" />
        </Button>
      </form>

      <div className="mt-5 pt-4 border-t border-border space-y-2">
        <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground text-center">
          Demo Account Quick Fill (uses real JWT login)
        </p>
        <div className="grid grid-cols-3 gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => fillDemo("aarav@demo.stgighouse.local")}
          >
            Student
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => fillDemo("campusclub@demo.stgighouse.local")}
          >
            Employer
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => fillDemo("admin@demo.stgighouse.local")}
          >
            Admin
          </Button>
        </div>
      </div>

      <p className="mt-4 text-center text-xs text-muted-foreground">
        New here?{" "}
        <Link to="/register" className="font-semibold text-red-600 hover:underline">
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { setAuthToken } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState<"student" | "employer">("student");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [branch, setBranch] = useState("B.Tech CSE");
  const [orgName, setOrgName] = useState("");
  const [demoToken, setDemoToken] = useState<string | null>(null);

  const registerMutation = useMutation({
    mutationFn: () =>
      apiRequest<{
        access_token: string;
        user: AuthUser;
        demo_verification_token?: string;
      }>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
          role,
          branch,
          organization_name: role === "employer" ? orgName || fullName : undefined,
        }),
      }),
    onSuccess: (data) => {
      setAuthToken(data.access_token, data.user);
      if (data.demo_verification_token) {
        setDemoToken(data.demo_verification_token);
      } else {
        redirectByRole(data.user.role, navigate);
      }
    },
  });

  if (demoToken) {
    return (
      <AuthShell title="Account Created!" subtitle="Verify your email to unlock your full badge.">
        <div className="space-y-4">
          <Alert variant="success">
            Welcome to <strong>st.GigHouse</strong>! In local prototype mode no SMTP email is sent.
            Copy this one-time verification token to test email verification:
          </Alert>
          <div className="rounded-xl border border-border bg-surface p-3 text-xs font-mono break-all">
            {demoToken}
          </div>
          <div className="flex gap-2">
            <Link to={`/verify-email?token=${encodeURIComponent(demoToken)}`} className="flex-1">
              <Button className="w-full">
                <MailCheck className="h-4 w-4" /> Verify Email Now
              </Button>
            </Link>
            <Button
              variant="outline"
              onClick={() => redirectByRole(role, navigate)}
            >
              Skip to App
            </Button>
          </div>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Join st.GigHouse"
      subtitle="Turn what you know into what you earn — or hire campus talent."
    >
      <form
        className="space-y-3.5"
        onSubmit={(e) => {
          e.preventDefault();
          registerMutation.mutate();
        }}
      >
        <div className="grid grid-cols-2 gap-2">
          <Button
            type="button"
            variant={role === "student" ? "default" : "outline"}
            onClick={() => setRole("student")}
          >
            I&apos;m a Student
          </Button>
          <Button
            type="button"
            variant={role === "employer" ? "default" : "outline"}
            onClick={() => setRole("employer")}
          >
            I&apos;m an Employer
          </Button>
        </div>
        <div className="space-y-1">
          <Label htmlFor="reg-name">Full Name</Label>
          <Input id="reg-name" required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <div className="space-y-1">
          <Label htmlFor="reg-email">Email</Label>
          <Input id="reg-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="space-y-1">
          <Label htmlFor="reg-pw">Password (min 8 characters)</Label>
          <Input id="reg-pw" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {role === "student" ? (
          <div className="space-y-1">
            <Label htmlFor="reg-branch">Branch / Major</Label>
            <Input id="reg-branch" value={branch} onChange={(e) => setBranch(e.target.value)} />
          </div>
        ) : (
          <div className="space-y-1">
            <Label htmlFor="reg-org">Organization / Club Name</Label>
            <Input
              id="reg-org"
              required
              placeholder="e.g., Campus Design Collective"
              value={orgName}
              onChange={(e) => setOrgName(e.target.value)}
            />
          </div>
        )}
        {registerMutation.isError && (
          <Alert variant="destructive">{(registerMutation.error as Error).message}</Alert>
        )}
        <Button type="submit" className="w-full" size="lg" disabled={registerMutation.isPending}>
          {registerMutation.isPending ? "Creating account..." : "Create Account"}
        </Button>
      </form>
      <p className="mt-4 text-center text-xs text-muted-foreground">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-red-600 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [response, setResponse] = useState<{
    message: string;
    email_sent?: boolean;
    demo_reset_token?: string | null;
    demo_reset_link?: string | null;
  } | null>(null);

  const mutation = useMutation({
    mutationFn: () =>
      apiRequest<{
        message: string;
        email_sent?: boolean;
        demo_reset_token?: string | null;
        demo_reset_link?: string | null;
      }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      }),
    onSuccess: (data) => setResponse(data),
  });

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Enter your registered email and we'll send a secure one-time reset link."
    >
      {response ? (
        <div className="space-y-4">
          <Alert variant={response.email_sent ? "success" : "info"}>{response.message}</Alert>
          {response.demo_reset_token && (
            <>
              <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                Local Demo Reset Link (SMTP not configured yet)
              </p>
              <div className="rounded-xl border border-border bg-surface p-3 text-xs font-mono break-all">
                {response.demo_reset_link || response.demo_reset_token}
              </div>
              <Link to={`/reset-password?token=${encodeURIComponent(response.demo_reset_token)}`}>
                <Button className="w-full">
                  <KeyRound className="h-4 w-4" /> Open Reset Password Page
                </Button>
              </Link>
            </>
          )}
          <div className="text-center">
            <Link to="/login" className="text-xs font-semibold text-red-600 hover:underline">
              ← Back to Sign In
            </Link>
          </div>
        </div>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            mutation.mutate();
          }}
        >
          <div className="space-y-1">
            <Label htmlFor="fp-email">Account Email</Label>
            <Input
              id="fp-email"
              type="email"
              required
              placeholder="you@gmail.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          {mutation.isError && (
            <Alert variant="destructive">{(mutation.error as Error).message}</Alert>
          )}
          <Button type="submit" className="w-full" size="lg" disabled={mutation.isPending}>
            {mutation.isPending ? "Sending reset link..." : "Send Reset Link"}
          </Button>
          <p className="text-center text-xs text-muted-foreground">
            Remembered your password?{" "}
            <Link to="/login" className="font-semibold text-red-600 hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      )}
    </AuthShell>
  );
}

export function ResetPasswordPage() {
  const params = new URLSearchParams(window.location.search);
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const mutation = useMutation({
    mutationFn: () =>
      apiRequest("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({
          token,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      }),
    onSuccess: () => setDone(true),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    if (newPassword.length < 8) {
      setLocalError("New password must be at least 8 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setLocalError("New password and confirm password do not match.");
      return;
    }
    mutation.mutate();
  };

  return (
    <AuthShell
      title="Set a new password"
      subtitle="Enter and confirm your new password. It will be securely hashed and saved to your account."
    >
      {done ? (
        <div className="space-y-4">
          <Alert variant="success">
            Password updated and saved securely in the database! You can now sign in with your new
            password.
          </Alert>
          <Link to="/login">
            <Button className="w-full" size="lg">
              Sign In with New Password
            </Button>
          </Link>
        </div>
      ) : (
        <form className="space-y-4" onSubmit={handleSubmit}>
          {!params.get("token") && (
            <div className="space-y-1">
              <Label htmlFor="rt-tok">Reset Token</Label>
              <Input
                id="rt-tok"
                required
                placeholder="Paste the token from your reset link"
                value={token}
                onChange={(e) => setToken(e.target.value)}
              />
            </div>
          )}
          <div className="space-y-1">
            <Label htmlFor="rt-pw">New Password (min 8 characters)</Label>
            <Input
              id="rt-pw"
              type="password"
              required
              minLength={8}
              placeholder="Enter new password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="rt-cpw">Confirm New Password</Label>
            <Input
              id="rt-cpw"
              type="password"
              required
              minLength={8}
              placeholder="Re-enter new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>
          {localError && <Alert variant="destructive">{localError}</Alert>}
          {mutation.isError && (
            <Alert variant="destructive">{(mutation.error as Error).message}</Alert>
          )}
          <Button type="submit" className="w-full" size="lg" disabled={mutation.isPending}>
            {mutation.isPending ? "Updating password..." : "Reset & Save Password"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export function VerifyEmailPage() {
  const params = new URLSearchParams(window.location.search);
  const [token, setToken] = useState(params.get("token") || "");
  const [verified, setVerified] = useState(false);

  const mutation = useMutation({
    mutationFn: () =>
      apiRequest("/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ token }),
      }),
    onSuccess: () => setVerified(true),
  });

  return (
    <AuthShell title="Verify your email" subtitle="Confirm your email token to activate your verified account badge.">
      {verified ? (
        <div className="space-y-4">
          <Alert variant="success">Your email has been verified!</Alert>
          <Link to="/login">
            <Button className="w-full">Continue to Login</Button>
          </Link>
        </div>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            mutation.mutate();
          }}
        >
          <div className="space-y-1">
            <Label htmlFor="ve-tok">Verification Token</Label>
            <Input id="ve-tok" required value={token} onChange={(e) => setToken(e.target.value)} />
          </div>
          {mutation.isError && <Alert variant="destructive">{(mutation.error as Error).message}</Alert>}
          <Button type="submit" className="w-full" disabled={mutation.isPending}>
            Verify Email
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export function AccessDeniedPage() {
  return (
    <AuthShell title="Access Denied" subtitle="You do not have permission to view this page.">
      <div className="space-y-4 text-center">
        <div className="mx-auto h-12 w-12 rounded-2xl bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300 flex items-center justify-center">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <Badge variant="destructive">403 Forbidden</Badge>
        <p className="text-xs text-muted-foreground">
          Administrative and employer actions are strictly role-protected on both the frontend and
          FastAPI backend.
        </p>
        <div className="flex gap-2 justify-center">
          <Link to="/">
            <Button variant="outline">Back Home</Button>
          </Link>
          <Link to="/login">
            <Button>Switch Account</Button>
          </Link>
        </div>
      </div>
    </AuthShell>
  );
}
