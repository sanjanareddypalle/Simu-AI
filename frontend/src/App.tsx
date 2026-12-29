import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/store/AuthContext";
import { ThemeProvider } from "@/store/ThemeContext";
import { ToastProvider } from "@/components/ui/Toast";
import { AppLayout } from "@/layouts/AppLayout";
import { LandingPage } from "@/pages/LandingPage";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { MarketplacePage } from "@/pages/MarketplacePage";
import { ScenarioBuilderPage } from "@/pages/ScenarioBuilderPage";
import { ScenarioPreviewPage } from "@/pages/ScenarioPreviewPage";
import { SimulationArenaPage } from "@/pages/SimulationArenaPage";
import { SimulationResultsPage } from "@/pages/SimulationResultsPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { HistoryPage } from "@/pages/HistoryPage";
import { AgentMonitoringPage } from "@/pages/AgentMonitoringPage";
import { TrainerDashboardPage } from "@/pages/TrainerDashboardPage";
import { AdminDashboardPage } from "@/pages/AdminDashboardPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { SettingsPage } from "@/pages/SettingsPage";

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-navy-950 text-slate-300 text-sm">
        Loading SimuVerse AI...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.some((r) => user.roles.includes(r))) {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Routes */}
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Authenticated Enterprise Shell */}
              <Route
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/marketplace" element={<MarketplacePage />} />
                <Route path="/scenarios/new" element={<ScenarioBuilderPage />} />
                <Route path="/scenarios/:id" element={<ScenarioPreviewPage />} />
                <Route path="/simulations/:id" element={<SimulationArenaPage />} />
                <Route path="/simulations/:id/results" element={<SimulationResultsPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/agents" element={<AgentMonitoringPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route
                  path="/trainer"
                  element={
                    <ProtectedRoute roles={["trainer", "admin"]}>
                      <TrainerDashboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/admin"
                  element={
                    <ProtectedRoute roles={["admin"]}>
                      <AdminDashboardPage />
                    </ProtectedRoute>
                  }
                />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}