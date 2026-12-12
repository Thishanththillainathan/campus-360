import "@testing-library/jest-dom/vitest";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../lib/auth";
import { clearStoredToken } from "../lib/api";
import { ForgotPasswordPage } from "../pages/ForgotPasswordPage";
import { ResetPasswordPage } from "../pages/ResetPasswordPage";
import { VerifyEmailPage } from "../pages/VerifyEmailPage";

describe("Email verification and password reset UI workflows", () => {
  beforeEach(() => {
    clearStoredToken();
    vi.restoreAllMocks();
  });

  it("verifies email token on VerifyEmailPage and renders success state", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/verify-email")) {
        return new Response(
          JSON.stringify({ message: "Email verified successfully.", email_verified: true }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/verify-email?token=sample_verification_token_12345"]}>
          <VerifyEmailPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText(/Email address verified/i)).toBeInTheDocument();
  });

  it("submits ForgotPasswordPage and displays generic confirmation message", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          message: "If an account exists for this email, a password reset link has been sent.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(
      <MemoryRouter>
        <ForgotPasswordPage />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/Email address/i), {
      target: { value: "aarav@campus360.in" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Send Reset Link/i }));

    expect(
      await screen.findByText(/If an account exists for this email, a password reset link has been sent/i)
    ).toBeInTheDocument();
  });

  it("submits ResetPasswordPage when passwords match", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ message: "Password reset successfully. You can now sign in." }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(
      <MemoryRouter initialEntries={["/reset-password?token=valid_reset_token_123456"]}>
        <ResetPasswordPage />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/^New password$/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.change(screen.getByLabelText(/Confirm new password/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Update Password/i }));

    expect(
      await screen.findByText(/Your password has been updated. You can now sign in./i)
    ).toBeInTheDocument();
  });
});
