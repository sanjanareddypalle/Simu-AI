import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Cpu,
  GitBranch,
  LineChart,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  Users,
} from "lucide-react";
import { Button, Card, ModeBadge } from "@/components/ui";
import { useAuth } from "@/store/AuthContext";
import { useTheme } from "@/store/ThemeContext";

const HIGHLIGHTS = [
  { icon: Bot, title: "12-Agent LangGraph System", desc: "Dedicated planning, persona, environment, evaluation, adaptive difficulty, and critic-reviser agents." },
  { icon: GitBranch, title: "Dynamic Branching Outcomes", desc: "Every decision deterministically shifts operational state, stakeholder mood, and outcome branches." },
  { icon: LineChart, title: "Evidence-Backed Rubrics", desc: "Weighted competency scoring (0–100) grounded in transcript excerpts with downloadable PDF & JSON reports." },
  { icon: Users, title: "Multi-Character Arenas", desc: "Realistic virtual stakeholders with distinct personalities, knowledge scopes, and evolving emotional states." },
  { icon: Sparkles, title: "Adaptive Difficulty Engine", desc: "Rolling performance thresholds and cooldown rules scale challenge smoothly from Beginner to Expert." },
  { icon: ShieldCheck, title: "Responsible AI Guardrails", desc: "Prompt-injection isolation, content moderation, RBAC, and zero leakage of hidden evaluation criteria." },
];

const CATEGORIES = [
  "Cybersecurity Incident Response",
  "Corporate Crisis Management",
  "Customer Service Training",
  "Software Engineering Simulation",
  "Interview Preparation",
  "Emergency Preparedness",
  "Business Decision-Making",
  "Custom Scenario Generator",
];

export function LandingPage() {
  const { user, llmMode } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      <header className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-xl bg-electric-600 text-white flex items-center justify-center">
            <Cpu className="h-5 w-5" />
          </div>
          <span className="font-bold text-lg tracking-tight">SimuVerse AI</span>
        </div>
        <div className="flex items-center gap-3">
          <ModeBadge mode={llmMode} />
          <button
            onClick={toggleTheme}
            className="p-2 rounded-xl border hover:bg-slate-100 dark:hover:bg-navy-800"
            aria-label="Toggle theme"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          {user ? (
            <Link to="/dashboard"><Button>Open Dashboard</Button></Link>
          ) : (
            <>
              <Link to="/login"><Button variant="ghost">Sign In</Button></Link>
              <Link to="/register"><Button>Get Started</Button></Link>
            </>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 pt-12 pb-20">
        <div className="max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-electric-500/30 bg-electric-500/10 text-electric-600 dark:text-electric-400 text-xs font-medium">
            <Cpu className="h-3.5 w-3.5" />
            Autonomous Scenario Generation &amp; Adaptive Simulation Platform
          </div>
          <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-tight text-slate-900 dark:text-white">
            Train Decision-Making Inside Living, Multi-Agent Simulations.
          </h1>
          <p className="text-lg text-slate-600 dark:text-slate-300 leading-relaxed">
            SimuVerse AI orchestrates 12 collaborating LangGraph agents and Google Gemini to generate realistic
            branching scenarios, simulate stakeholder teams, adapt difficulty in real time, and deliver
            evidence-based performance debriefs.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link to={user ? "/marketplace" : "/register"}>
              <Button size="lg">
                Launch Flagship Simulation <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="outline" size="lg">Sign In to Demo Accounts</Button>
            </Link>
          </div>
        </div>

        <section className="mt-16 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {HIGHLIGHTS.map(({ icon: Icon, title, desc }) => (
            <Card key={title} className="p-6 space-y-3 hover:border-electric-500/40 transition-colors">
              <div className="h-10 w-10 rounded-xl bg-electric-500/10 text-electric-500 flex items-center justify-center">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="font-semibold text-base text-slate-900 dark:text-white">{title}</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
            </Card>
          ))}
        </section>

        <section className="mt-16">
          <h2 className="text-2xl font-bold mb-6">Eight Specialized Training Domains</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {CATEGORIES.map((name) => (
              <div
                key={name}
                className="rounded-xl border bg-white dark:bg-navy-900 px-4 py-3 text-sm font-medium text-slate-800 dark:text-slate-200 flex items-center justify-between"
              >
                <span>{name}</span>
                <ArrowRight className="h-3.5 w-3.5 text-electric-500 shrink-0" />
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}