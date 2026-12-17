import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, QrCode, Search, ShieldAlert, ShieldCheck, XCircle } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input } from "../../components/ui/Input";
import { ApiError, apiRequest, resolveApiUrl } from "../../lib/api";

interface PublicVerificationResult {
  credential_code: string;
  credential_type: string;
  title: string;
  issuer_name: string;
  description: string;
  holder_name: string;
  holder_university: string | null;
  holder_department: string | null;
  passport_slug: string | null;
  status: string;
  is_authentic: boolean;
  integrity_verified: boolean;
  issued_at: string;
  expires_at: string | null;
  reviewed_at: string | null;
  revoked_at: string | null;
  revoked_reason: string | null;
  qr_svg_url: string;
}

export function VerifyCredentialPage() {
  const { credentialCode } = useParams<{ credentialCode?: string }>();
  const navigate = useNavigate();
  const [codeInput, setCodeInput] = useState(credentialCode || "");
  const [result, setResult] = useState<PublicVerificationResult | null>(null);
  const [loading, setLoading] = useState(Boolean(credentialCode));
  const [error, setError] = useState<string | null>(null);

  const lookupCode = useCallback(async (code: string) => {
    const trimmed = code.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await apiRequest<PublicVerificationResult>(
        `/api/v1/credentials/verify/${encodeURIComponent(trimmed)}`
      );
      setResult(data);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Credential code could not be verified."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (credentialCode) {
      setCodeInput(credentialCode);
      void lookupCode(credentialCode);
    }
  }, [credentialCode, lookupCode]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!codeInput.trim()) return;
    navigate(`/verify/${encodeURIComponent(codeInput.trim())}`);
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2 text-brand-primary">
              <QrCode className="h-5 w-5" />
              <span className="text-xs font-bold uppercase tracking-wider">
                CAMPUS 360 Public Verification Ledger
              </span>
            </div>
            <h1 className="mt-1 font-display text-2xl font-bold text-slate-900">
              Verify Digital Credential
            </h1>
            <p className="text-sm text-slate-600">
              Check server-side cryptographic integrity, verification status, revocation, and expiry.
            </p>
          </div>
          <Link to="/">
            <Button variant="secondary" className="px-3 py-1.5 text-xs">
              Back to CAMPUS 360
            </Button>
          </Link>
        </div>

        <Card className="p-5">
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <Input
              label="Credential Code"
              value={codeInput}
              onChange={(e) => setCodeInput(e.target.value)}
              placeholder="Enter credential code (e.g. C360-CERT-XXXXXXXXXX)"
            />
            <Button type="submit" disabled={loading || !codeInput.trim()}>
              <Search className="mr-1.5 h-4 w-4" />
              {loading ? "Checking..." : "Verify"}
            </Button>
          </form>
        </Card>

        {error && <ErrorBanner message={error} />}

        {result && (
          <Card className="p-6">
            <div className="flex flex-col gap-6 md:flex-row md:items-start md:justify-between">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  {result.is_authentic ? (
                    <Badge tone="primary">
                      <CheckCircle2 className="mr-1 inline h-3.5 w-3.5" /> Verified & Authentic
                    </Badge>
                  ) : result.status === "revoked" || result.status === "rejected" || result.status === "expired" ? (
                    <Badge tone="danger">
                      <XCircle className="mr-1 inline h-3.5 w-3.5" /> {result.status.toUpperCase()}
                    </Badge>
                  ) : (
                    <Badge tone="warning">
                      <ShieldAlert className="mr-1 inline h-3.5 w-3.5" /> {result.status.toUpperCase()}
                    </Badge>
                  )}
                  <Badge tone="neutral">{result.credential_type.replace("_", " ")}</Badge>
                </div>

                <div>
                  <h2 className="font-display text-xl font-bold text-slate-900">
                    {result.title}
                  </h2>
                  <p className="mt-1 text-sm text-slate-600">
                    Issued by <strong>{result.issuer_name}</strong>
                  </p>
                </div>

                {result.description && (
                  <p className="text-sm text-slate-700">{result.description}</p>
                )}

                <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-2">
                  <div>
                    <span className="text-slate-500">Credential Holder</span>
                    <p className="mt-0.5 font-semibold text-slate-900">{result.holder_name}</p>
                  </div>
                  <div>
                    <span className="text-slate-500">Credential Code</span>
                    <p className="mt-0.5 font-mono font-semibold text-slate-900">
                      {result.credential_code}
                    </p>
                  </div>
                  {(result.holder_university || result.holder_department) && (
                    <div>
                      <span className="text-slate-500">Affiliation</span>
                      <p className="mt-0.5 font-medium text-slate-800">
                        {[result.holder_department, result.holder_university].filter(Boolean).join(" · ")}
                      </p>
                    </div>
                  )}
                  <div>
                    <span className="text-slate-500">Issued Date</span>
                    <p className="mt-0.5 font-medium text-slate-800">
                      {new Date(result.issued_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-500">HMAC Integrity</span>
                    <p className="mt-0.5 font-medium text-slate-800">
                      {result.integrity_verified ? "Cryptographic Hash Valid" : "Hash Mismatch"}
                    </p>
                  </div>
                  {result.expires_at && (
                    <div>
                      <span className="text-slate-500">Expires On</span>
                      <p className="mt-0.5 font-medium text-slate-800">
                        {new Date(result.expires_at).toLocaleDateString()}
                      </p>
                    </div>
                  )}
                </div>

                {result.revoked_reason && (
                  <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
                    <strong>Revocation Note:</strong> {result.revoked_reason}
                  </div>
                )}

                {result.passport_slug && (
                  <Link
                    to={`/passport/${result.passport_slug}`}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-brand-primary hover:underline"
                  >
                    <ShieldCheck className="h-4 w-4" /> View Public Skill Passport
                  </Link>
                )}
              </div>

              <div className="flex shrink-0 flex-col items-center rounded-xl border border-slate-200 bg-white p-4">
                <img
                  src={resolveApiUrl(result.qr_svg_url)}
                  alt={`QR code for ${result.credential_code}`}
                  className="h-40 w-40"
                />
                <span className="mt-2 font-mono text-[11px] text-slate-500">
                  {result.credential_code}
                </span>
              </div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
