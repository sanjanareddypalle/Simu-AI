import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Play,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui";
import { api } from "@/services/api";
import { useAuth } from "@/store/AuthContext";
import type { DashboardAnalytics } from "@/types";
import { difficultyBadgeVariant, formatDate, formatScore } from "@/utils/cn";

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<DashboardAnalytics>("/analytics/dashboard")
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28" />)}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (!data) {
    return (
      <EmptyState
        icon={<Target className="h-6 w-6" />}
        title="Unable to load dashboard"
        description="Check that the backend API is running and try refreshing."
      />
    );
  }

  const kpis = [
    { label: "Total Simulations", value: data.total_simulations, icon: Play, color: "text-electric-500" },
    { label: "Completed", value: `${data.completed_simulations} (${data.completion_rate}%)`, icon: CheckCircle2, color: "text-emerald-500" },
    { label: "Average Score", value: `${data.average_score}/100`, icon: TrendingUp, color: "text-violetaccent-500" },
    { label: "Competency Level", value: data.current_competency_level, icon: Award, color: "text-amber-500" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Welcome back, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track your adaptive training progress, recent simulations, and recommended scenarios.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/scenarios/new">
            <Button variant="secondary"><Sparkles className="h-4 w-4" /> Build Custom Scenario</Button>
          </Link>
          <Link to="/marketplace">
            <Button>Browse Marketplace <ArrowRight className="h-4 w-4" /></Button>
          </Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map(({ label, value, icon: Icon, color }) => (
          <Card key={label} className="p-5 flex items-center justify-between">
            <div>
              <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</div>
              <div className="text-2xl font-bold mt-1 text-slate-900 dark:text-white">{value}</div>
            </div>
            <div className={`h-10 w-10 rounded-xl bg-slate-100 dark:bg-navy-800 flex items-center justify-center ${color}`}>
              <Icon className="h-5 w-5" />
            </div>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-base">Performance Trend</h2>
            <Badge variant="info">{data.generation_mode.toUpperCase()} ENGINE</Badge>
          </div>
          {data.performance_trends.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-500">
              Complete a simulation turn to populate your performance trend chart.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.performance_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0F172A", border: "1px solid #1E293B", borderRadius: 12, color: "#fff" }}
                  />
                  <Line type="monotone" dataKey="score" stroke="#3B82F6" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-6 space-y-4">
          <h2 className="font-semibold text-base">Recommended Simulations</h2>
          <div className="space-y-3">
            {data.recommended_scenarios.map((sc) => (
              <button
                key={sc.id}
                onClick={() => navigate(`/scenarios/${sc.id}`)}
                className="w-full text-left p-3 rounded-xl border hover:border-electric-500/50 hover:bg-electric-500/5 transition-colors"
              >
                <div className="font-medium text-sm text-slate-900 dark:text-white">{sc.title}</div>
                <div className="flex items-center justify-between mt-1.5 text-xs text-slate-500">
                  <span>{sc.category_name}</span>
                  <Badge variant={difficultyBadgeVariant(sc.difficulty)}>{sc.difficulty}</Badge>
                </div>
              </button>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-base">Recent Activity</h2>
          <Link to="/history" className="text-xs text-electric-500 hover:underline font-medium">View full history</Link>
        </div>
        {data.recent_activity.length === 0 ? (
          <p className="text-sm text-slate-500">No simulation runs yet. Start one from the marketplace!</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-slate-500 border-b">
                <tr>
                  <th className="py-2.5 pr-4">Scenario</th>
                  <th className="py-2.5 pr-4">Difficulty</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Score</th>
                  <th className="py-2.5 pr-4">Updated</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {data.recent_activity.map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 pr-4 font-medium">{item.scenario_title}</td>
                    <td className="py-3 pr-4"><Badge variant={difficultyBadgeVariant(item.difficulty)}>{item.difficulty}</Badge></td>
                    <td className="py-3 pr-4 capitalize text-slate-500">{item.status}</td>
                    <td className="py-3 pr-4 font-semibold">{formatScore(item.score)}</td>
                    <td className="py-3 pr-4 text-slate-500">{formatDate(item.updated_at)}</td>
                    <td className="py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => navigate(item.status === "completed" ? `/simulations/${item.id}/results` : `/simulations/${item.id}`)}
                      >
                        {item.status === "completed" ? "Results" : "Resume"}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}