import { useState, type FormEvent } from "react";
import { CheckCircle2 } from "lucide-react";
import { Link } from "react-router-dom";
import { BrandMark } from "../components/layout/BrandMark";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input } from "../components/ui/Input";
import { ApiError, apiRequest } from "../lib/api";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<{ message: string }>(
        "/api/v1/auth/forgot-password",
        {
          method: "POST",
          body: JSON.stringify({ email }),
        },
        { skipAuth: true }
      );
      setNotice(res.message);
    } catch (err: unknown) {
      setError(
        err instanceof ApiError ? err.message : "Could not process password reset request."
      );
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
          <h1 className="font-serif text-2xl font-semibold text-ink">Forgot your password?</h1>
          <p className="mt-1 text-sm text-muted">
            Enter your registered email address and we will send a single-use password reset link.
          </p>

          {error ? (
            <div className="mt-4">
              <ErrorBanner message={error} onDismiss={() => setError(null)} />
            </div>
          ) : null}

          {notice ? (
            <div
              role="status"
              className="mt-4 flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-soft px-4 py-3 text-sm text-primary"
            >
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{notice}</span>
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
            <Button type="submit" loading={submitting} className="w-full">
              Send Reset Link
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-muted">
            Remembered your password?{" "}
            <Link to="/login" className="font-medium text-primary hover:underline">
              Back to Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
