import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { History, Play } from "lucide-react";
import { Badge, Button, Card, EmptyState, ModeBadge, Skeleton } from "@/components/ui";
import { api } from "@/services/api";
import type { SimulationHistoryItem } from "@/types";
import { difficultyBadgeVariant, formatDate, formatScore } from "@/utils/cn";

export function HistoryPage() {
  const navigate = useNavigate();
  const [items, setItems] = useState<SimulationHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<SimulationHistoryItem[]>("/simulations")
      .then((res) => setItems(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Skeleton className="h-80" />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Simulation History</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Resume paused or active sessions or revisit completed performance debriefs.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon={<History className="h-6 w-6" />}
          title="No simulations yet"
          description="Launch your first adaptive simulation from the Marketplace."
          action={<Button onClick={() => navigate("/marketplace")}><Play className="h-4 w-4" /> Browse Scenarios</Button>}
        />
      ) : (
        <Card className="p-6 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-slate-500 border-b">
              <tr>
                <th className="py-2.5 pr-4">Scenario</th>
                <th className="py-2.5 pr-4">Category</th>
                <th className="py-2.5 pr-4">Difficulty</th>
                <th className="py-2.5 pr-4">Progress</th>
                <th className="py-2.5 pr-4">Branch</th>
                <th className="py-2.5 pr-4">Score</th>
                <th className="py-2.5 pr-4">Mode</th>
                <th className="py-2.5 pr-4">Started</th>
                <th className="py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((item) => (
                <tr key={item.id}>
                  <td className="py-3 pr-4 font-semibold">{item.scenario_title}</td>
                  <td className="py-3 pr-4 text-xs text-slate-500">{item.category_name}</td>
                  <td className="py-3 pr-4"><Badge variant={difficultyBadgeVariant(item.current_difficulty)}>{item.current_difficulty}</Badge></td>
                  <td className="py-3 pr-4 text-xs">{item.current_turn}/{item.max_turns} ({item.status})</td>
                  <td className="py-3 pr-4 text-xs capitalize">{item.active_branch.replace(/_/g, " ")}</td>
                  <td className="py-3 pr-4 font-bold">{formatScore(item.latest_score)}</td>
                  <td className="py-3 pr-4"><ModeBadge mode={item.generation_mode} /></td>
                  <td className="py-3 pr-4 text-xs text-slate-500">{formatDate(item.started_at)}</td>
                  <td className="py-3 text-right">
                    <Button
                      size="sm"
                      variant={item.status === "completed" ? "outline" : "primary"}
                      onClick={() => navigate(item.status === "completed" ? `/simulations/${item.id}/results` : `/simulations/${item.id}`)}
                    >
                      {item.status === "completed" ? "Report" : "Resume"}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}