import "@testing-library/jest-dom/vitest";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../lib/auth";
import { ProtectedRoute } from "../components/layout/ProtectedRoute";
import { clearStoredToken, getStoredToken, setStoredToken } from "../lib/api";

describe("Authentication and ProtectedRoute", () => {
  beforeEach(() => {
    clearStoredToken();
    vi.restoreAllMocks();
  });

  it("stores and clears access token in sessionStorage", () => {
    expect(getStoredToken()).toBeNull();
    setStoredToken("sample.jwt.token");
    expect(getStoredToken()).toBe("sample.jwt.token");
    clearStoredToken();
    expect(getStoredToken()).toBeNull();
  });

  it("redirects unauthenticated users to /login", async () => {
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/dashboard"]}>
          <Routes>
            <Route path="/login" element={<div>Login Screen</div>} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <div>Private Dashboard</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText("Login Screen")).toBeInTheDocument();
  });
});
