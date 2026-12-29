import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Cpu } from "lucide-react";
import { Button, Card, Input } from "@/components/ui";
import { useAuth } from "@/store/AuthContext";
import { useToast } from "@/components/ui/Toast";
import { getApiErrorMessage } from "@/services/api";

export function RegisterPage() {
  const { register } = useAuth();
  const { push } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", organization: "", job_title: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register(form);
      push("Account created! Welcome to SimuVerse AI.", "success");
      navigate("/dashboard");
    } catch (err) {
      setError(getApiErrorMessage(err, "Registration failed."));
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
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Create your learner account</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Start running adaptive AI simulations in seconds.</p>
        </div>
        <Card className="p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-600 dark:text-rose-400 text-sm px-3.5 py-2.5">
                {error}
              </div>
            )}
            <div className="space-y-1">
              <label className="text-xs font-medium">Full Name</label>
              <Input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Jordan Rivera" />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium">Email</label>
              <Input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="jordan@example.com" />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium">Password (8+ chars, upper, lower, digit)</label>
              <Input type="password" required minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="StrongPass1!" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-xs font-medium">Organization</label>
                <Input value={form.organization} onChange={(e) => setForm({ ...form, organization: e.target.value })} placeholder="Northstar Labs" />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium">Job Title</label>
                <Input value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} placeholder="Engineer" />
              </div>
            </div>
            <Button type="submit" className="w-full" loading={submitting}>Create Account</Button>
          </form>
        </Card>
        <p className="text-center text-sm text-slate-500 dark:text-slate-400">
          Already registered?{" "}
          <Link to="/login" className="text-electric-600 dark:text-electric-400 font-medium hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}