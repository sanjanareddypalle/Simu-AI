import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, Skeleton } from "@/components/ui";
import { api } from "@/services/api";

interface PerfData {
  dimension_averages: Array<{ dimension: string; score: number }>;
  score_history: Array<{ index: number; score: number; turn: number; date: string }>;
  branch_distribution: Array<{ branch: string; count: number }>;
}

interface ProgressData {
  total_objectives_attempted: number;
  total_objectives_completed: number;
  objective_mastery_pct: number;
  sessions_by_difficulty: Record<string, number>;
  total_tokens_used: number;
}

export function AnalyticsPage() {
  const [perf, setPerf] = useState<PerfData | null>(null);
  const [prog, setProg] = useState<ProgressData | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<PerfData>("/analytics/performance"),
      api.get<ProgressData>("/analytics/progress"),
    ]).then(([p1, p2]) => {
      setPerf(p1.data);
      setProg(p2.data);
    });
  }, []);

  if (!perf || !prog) {
    return <div className="grid md:grid-cols-2 gap-6">{[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-72" />)}</div>;
  }

  const diffData = Object.entries(prog.sessions_by_difficulty).map(([level, count]) => ({ level, count }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Performance Analytics</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Aggregate competency mastery, turn-by-turn progression, and outcome branch distribution.
        </p>
      </div>

      <div className="grid sm:grid-cols-3 gap-4">
        <Card className="p-5">
          <div className="text-xs text-slate-500">Objective Mastery</div>
          <div className="text-3xl font-bold mt-1 text-electric-500">{prog.objective_mastery_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">{prog.total_objectives_completed} / {prog.total_objectives_attempted} completed</div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-slate-500">Evaluated Turns Tracked</div>
          <div className="text-3xl font-bold mt-1 text-violetaccent-500">{perf.score_history.length}</div>
          <div className="text-xs text-slate-500 mt-1">Evidence-backed rubric scoring</div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-slate-500">Total Tokens Accounted</div>
          <div className="text-3xl font-bold mt-1 text-emerald-500">{prog.total_tokens_used.toLocaleString()}</div>
          <div className="text-xs text-slate-500 mt-1">Across multi-agent workflows</div>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-6">
          <h2 className="font-semibold mb-4">Average Competency Profile</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={perf.dimension_averages}>
                <PolarGrid stroke="rgba(148,163,184,0.3)" />
                <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 100]} />
                <Radar dataKey="score" stroke="#7C3AED" fill="#7C3AED" fillOpacity={0.35} />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", border: "1px solid #1E293B", borderRadius: 12, color: "#fff" }} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-6">
          <h2 className="font-semibold mb-4">Turn-by-Turn Score Progression</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={perf.score_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="index" stroke="#94a3b8" />
                <YAxis domain={[0, 100]} stroke="#94a3b8" />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", border: "1px solid #1E293B", borderRadius: 12, color: "#fff" }} />
                <Line type="monotone" dataKey="score" stroke="#3B82F6" strokeWidth={2.5} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-6">
          <h2 className="font-semibold mb-4">Outcome Branch Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={perf.branch_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="branch" tick={{ fontSize: 10 }} stroke="#94a3b8" />
                <YAxis allowDecimals={false} stroke="#94a3b8" />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", border: "1px solid #1E293B", borderRadius: 12, color: "#fff" }} />
                <Bar dataKey="count" fill="#3B82F6" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-6">
          <h2 className="font-semibold mb-4">Sessions by Difficulty Level</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={diffData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="level" stroke="#94a3b8" />
                <YAxis allowDecimals={false} stroke="#94a3b8" />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", border: "1px solid #1E293B", borderRadius: 12, color: "#fff" }} />
                <Bar dataKey="count" fill="#10B981" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}