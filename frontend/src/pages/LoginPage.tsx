import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Cpu, Lock, Mail } from "lucide-react";
import { Button, Card, Input, ModeBadge } from "@/components/ui";
import { useAuth } from "@/store/AuthContext";
import { useToast } from "@/components/ui/Toast";
import { getApiErrorMessage } from "@/services/api";

const DEMO_ACCOUNTS = [
  { label: "Learner", email: "learner@simuverse.ai", desc: "Simulations & reports" },
  { label: "Trainer", email: "trainer@simuverse.ai", desc: "Rubrics & approvals" },
  { label: "Admin", email: "admin@simuverse.ai", desc: "Users, logs & settings" },
];

export function LoginPage() {
  const { login, llmMode } = useAuth();
  const { push } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      push(`Welcome back, ${user.full_name}`, "success");
      navigate("/dashboard");
    } catch (err) {
      setError(getApiErrorMessage(err, "Invalid email or password."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-navy-950 p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <Link to="/" className="h-12 w-12 rounded-2xl bg-electric-600 text-white flex items-center justify-center">
            <Cpu className="h-6 w-6" />
          </Link>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Sign in to SimuVerse AI</h1>
          <ModeBadge mode={llmMode} />
        </div>

        <Card className="p-6 space-y-5">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-sm px-3.5 py-2.5">
                {error}
              </div>
            )}
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5" /> Email address
              </label>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@organization.com"
                autoComplete="email"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
                <Lock className="h-3.5 w-3.5" /> Password
              </label>
              <Input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
              />
            </div>
            <Button type="submit" className="w-full" loading={submitting}>Sign In</Button>
          </form>

          <div className="pt-4 border-t space-y-2">
            <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Quick-fill seeded demo account (password: <code className="font-mono">SimuVerse@2026!</code>)
            </div>
            <div className="grid grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword("SimuVerse@2026!");
                  }}
                  className="rounded-xl border px-2 py-2 text-left hover:border-electric-500/50 hover:bg-electric-500/5 transition-colors"
                >
                  <div className="text-xs font-semibold text-slate-900 dark:text-white">{acc.label}</div>
                  <div className="text-[10px] text-slate-500 dark:text-slate-400 truncate">{acc.desc}</div>
                </button>
              ))}
            </div>
          </div>
        </Card>

        <p className="text-center text-sm text-slate-500 dark:text-slate-400">
          New to SimuVerse AI?{" "}
          <Link to="/register" className="text-electric-600 dark:text-electric-400 font-medium hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}