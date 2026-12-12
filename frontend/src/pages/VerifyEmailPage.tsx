import { useEffect, useRef, useState, type FormEvent } from "react";
import { CheckCircle2, MailCheck } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { BrandMark } from "../components/layout/BrandMark";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input } from "../components/ui/Input";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");
  const { user, refreshSession } = useAuth();

  const attemptedTokenRef = useRef<string | null>(null);
  const [verifying, setVerifying] = useState(Boolean(token));
  const [verified, setVerified] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [resendEmail, setResendEmail] = useState("");
  const [resending, setResending] = useState(false);
  const [resendNotice, setResendNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!token || attemptedTokenRef.current === token) return;
    attemptedTokenRef.current = token;
    setVerifying(true);
    setError(null);

    apiRequest<{ message: string; email_verified: boolean }>(
      "/api/v1/auth/verify-email",
      {
        method: "POST",
        body: JSON.stringify({ token }),
      },
      { skipAuth: true }
    )
      .then(async () => {
        setVerified(true);
        if (user) {
          await refreshSession();
        }
      })
      .catch((err: unknown) => {
        setError(
          err instanceof ApiError
            ? err.message
            : "This verification link is invalid or has expired."
        );
      })
      .finally(() => setVerifying(false));
  }, [token, user, refreshSession]);

  const handleResend = async (e: FormEvent) => {
    e.preventDefault();
    setResending(true);
    setError(null);
    setResendNotice(null);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/auth/resend-verification", {
        method: "POST",
        body: JSON.stringify({ email: resendEmail || undefined }),
      });
      setResendNotice(res.message);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not resend verification email.");
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface px-4 py-12">
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex justify-center">
          <BrandMark to="/" />
        </div>
        <Card>
          <div className="flex items-center gap-2 text-primary">
            <MailCheck className="h-5 w-5" aria-hidden="true" />
            <span className="font-mono text-xs uppercase tracking-wide">Email Verification</span>
          </div>
          <h1 className="mt-2 font-serif text-2xl font-semibold text-ink">
            {verifying
              ? "Verifying your email..."
              : verified
                ? "Email address verified"
                : "Verify your CAMPUS 360 email"}
          </h1>

          {verifying ? (
            <div className="mt-4 space-y-3">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-2/3" />
            </div>
          ) : verified ? (
            <div className="mt-4 space-y-4">
              <div
                role="status"
                className="flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-soft px-4 py-3 text-sm text-primary"
              >
                <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>Your email has been verified. Your account is ready.</span>
              </div>
              <Link
                to={user ? "/dashboard" : "/login"}
                className="inline-flex w-full items-center justify-center rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-hover"
              >
                {user ? "Return to Dashboard" : "Continue to Sign in"}
              </Link>
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}
              {resendNotice ? (
                <div
                  role="status"
                  className="rounded-lg border border-primary/20 bg-primary-soft px-4 py-3 text-sm text-primary"
                >
                  {resendNotice}
                </div>
              ) : null}
              <p className="text-sm text-muted">
                Need a fresh verification link? Enter your registered email address below.
              </p>
              <form onSubmit={(e) => void handleResend(e)} className="space-y-4">
                <Input
                  label="Email address"
                  type="email"
                  required={!user}
                  placeholder="aarav@college.edu"
                  value={resendEmail}
                  onChange={(e) => setResendEmail(e.target.value)}
                />
                <Button type="submit" loading={resending} className="w-full">
                  Resend Verification Email
                </Button>
              </form>
              <p className="text-center text-sm text-muted">
                <Link to="/login" className="font-medium text-primary hover:underline">
                  Back to Sign in
                </Link>
              </p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
