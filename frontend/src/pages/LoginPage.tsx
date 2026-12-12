import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { BrandMark } from "../components/layout/BrandMark";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input } from "../components/ui/Input";
import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";

export function LoginPage() {
  const { login, sessionExpiredNotice, clearSessionNotice } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from;

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    clearSessionNotice();
    setSubmitting(true);
    try {
      const loggedInUser = await login(email, password);
      if (!loggedInUser.onboarding_completed) {
        navigate("/onboarding", { replace: true });
      } else {
        navigate(from && from !== "/login" ? from : "/dashboard", { replace: true });
      }
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface px-4 py-12">
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex justify-center">
          <BrandMark to="/" />
        </div>
        <Card>
          <h1 className="font-serif text-2xl font-semibold text-ink">Welcome back</h1>
          <p className="mt-1 text-sm text-muted">
            Sign in to view your skill-gap analysis and adaptive roadmap.
          </p>

          {sessionExpiredNotice ? (
            <div className="mt-4">
              <ErrorBanner message={sessionExpiredNotice} onDismiss={clearSessionNotice} />
            </div>
          ) : null}

          {error ? (
            <div className="mt-4">
              <ErrorBanner message={error} onDismiss={() => setError(null)} />
            </div>
          ) : null}

          <form onSubmit={(e) => void handleSubmit(e)} className="mt-5 space-y-4">
            <Input
              label="Email address"
              type="email"
              required
              placeholder="aarav@college.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <Input
              label="Password"
              type="password"
              required
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <div className="flex justify-end">
              <Link to="/forgot-password" className="text-xs font-medium text-primary hover:underline">
                Forgot password?
              </Link>
            </div>
            <Button type="submit" loading={submitting} className="w-full">
              Sign in
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-muted">
            New to CAMPUS 360?{" "}
            <Link to="/register" className="font-medium text-primary hover:underline">
              Create an account
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
