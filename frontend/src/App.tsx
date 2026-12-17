import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/layout/ProtectedRoute";
import { AuthProvider } from "./lib/auth";
import { LocaleProvider } from "./lib/locale";
import { AssessmentPage } from "./pages/AssessmentPage";
import { CareersExplorerPage } from "./pages/CareersExplorerPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EcosystemPage } from "./pages/EcosystemPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { GapAnalysisPage } from "./pages/GapAnalysisPage";
import { GovernancePage } from "./pages/GovernancePage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { AdminDashboardPage } from "./modules/admin/AdminDashboardPage";
import { AchievementCenter } from "./modules/achievements/AchievementCenter";
import { CampusConnectPage } from "./modules/campus-connect/CampusConnectPage";
import { CareerIntelligencePage } from "./modules/career-intelligence/CareerIntelligencePage";
import { VerifyCredentialPage } from "./modules/credentials/VerifyCredentialPage";
import { GrowthAnalyticsPage } from "./modules/growth-analytics/GrowthAnalyticsPage";
import { LearningCenterPage } from "./modules/learning/LearningCenterPage";
import { MentorshipHub } from "./modules/mentorship/MentorshipHub";
import { OpportunityHub } from "./modules/opportunities/OpportunityHub";
import { PassportPage } from "./modules/passport/PassportPage";
import { PublicPassportPage } from "./modules/passport/PublicPassportPage";
import { TeamsPage } from "./modules/teams/TeamsPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { PlacementPage } from "./pages/PlacementPage";
import { PlannerPage } from "./pages/PlannerPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ProjectsLabPage } from "./pages/ProjectsLabPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { RoadmapPage } from "./pages/RoadmapPage";
import { TaxonomyAdminPage } from "./pages/TaxonomyAdminPage";
import { VerifyEmailPage } from "./pages/VerifyEmailPage";

export default function App() {
  return (
    <LocaleProvider>
      <AuthProvider>
        <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/passport/:slug" element={<PublicPassportPage />} />
          <Route path="/verify" element={<VerifyCredentialPage />} />
          <Route path="/verify/:credentialCode" element={<VerifyCredentialPage />} />
          <Route
            path="/career-intelligence"
            element={
              <ProtectedRoute requireOnboarding>
                <CareerIntelligencePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/growth-analytics"
            element={
              <ProtectedRoute requireOnboarding>
                <GrowthAnalyticsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/campus-connect"
            element={
              <ProtectedRoute requireOnboarding>
                <CampusConnectPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/learning-center"
            element={
              <ProtectedRoute requireOnboarding>
                <LearningCenterPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute>
                <AdminDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/passport"
            element={
              <ProtectedRoute requireOnboarding>
                <PassportPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/opportunities"
            element={
              <ProtectedRoute requireOnboarding>
                <OpportunityHub />
              </ProtectedRoute>
            }
          />
          <Route
            path="/achievements"
            element={
              <ProtectedRoute requireOnboarding>
                <AchievementCenter />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teams"
            element={
              <ProtectedRoute requireOnboarding>
                <TeamsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/mentorship"
            element={
              <ProtectedRoute requireOnboarding>
                <MentorshipHub />
              </ProtectedRoute>
            }
          />
          <Route
            path="/onboarding"
            element={
              <ProtectedRoute>
                <OnboardingPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute requireOnboarding>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assess"
            element={
              <ProtectedRoute requireOnboarding>
                <AssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/gaps"
            element={
              <ProtectedRoute requireOnboarding>
                <GapAnalysisPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/roadmap"
            element={
              <ProtectedRoute requireOnboarding>
                <RoadmapPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/planner"
            element={
              <ProtectedRoute requireOnboarding>
                <PlannerPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/taxonomy"
            element={
              <ProtectedRoute>
                <TaxonomyAdminPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/careers"
            element={
              <ProtectedRoute>
                <CareersExplorerPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects"
            element={
              <ProtectedRoute requireOnboarding>
                <ProjectsLabPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/placement"
            element={
              <ProtectedRoute requireOnboarding>
                <PlacementPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/ecosystem"
            element={
              <ProtectedRoute requireOnboarding>
                <EcosystemPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/governance"
            element={
              <ProtectedRoute requireOnboarding>
                <GovernancePage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </BrowserRouter>
      </AuthProvider>
    </LocaleProvider>
  );
}
