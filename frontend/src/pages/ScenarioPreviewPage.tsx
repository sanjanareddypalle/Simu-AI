import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Clock, GitBranch, Play, ShieldAlert, Target, Users } from "lucide-react";
import { Badge, Button, Card, ModeBadge, Skeleton } from "@/components/ui";
import { api, getApiErrorMessage } from "@/services/api";
import { useToast } from "@/components/ui/Toast";
import type { ScenarioDetail } from "@/types";
import { difficultyBadgeVariant, initials } from "@/utils/cn";

export function ScenarioPreviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { push } = useToast();
  const [scenario, setScenario] = useState<ScenarioDetail | null>(null);
  const [adaptiveEnabled, setAdaptiveEnabled] = useState(true);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    if (!id) return;
    api.get<ScenarioDetail>(`/scenarios/${id}`).then((res) => setScenario(res.data));
  }, [id]);

  const handleStart = async () => {
    if (!scenario) return;
    setStarting(true);
    try {
      const { data } = await api.post("/simulations/start", {
        scenario_id: scenario.id,
        adaptive_enabled: adaptiveEnabled,
      });
      navigate(`/simulations/${data.id}`);
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    } finally {
      setStarting(false);
    }
  };

  if (!scenario) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <button onClick={() => navigate("/marketplace")} className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-900 dark:hover:text-white">
        <ArrowLeft className="h-4 w-4" /> Back to Marketplace
      </button>

      <Card className="p-6 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2 max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={difficultyBadgeVariant(scenario.difficulty)}>{scenario.difficulty}</Badge>
              <Badge variant="neutral">{scenario.category_name}</Badge>
              <ModeBadge mode={scenario.generation_mode} />
              <span className="text-xs text-slate-500 inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" /> ~{scenario.estimated_minutes} min • {scenario.max_turns} turns max
              </span>
            </div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white">{scenario.title}</h1>
            <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{scenario.description}</p>
          </div>

          <div className="flex flex-col items-end gap-3">
            <label className="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={adaptiveEnabled}
                onChange={(e) => setAdaptiveEnabled(e.target.checked)}
                className="rounded border-slate-300"
              />
              Enable Adaptive Difficulty
            </label>
            <Button size="lg" loading={starting} onClick={handleStart}>
              <Play className="h-4 w-4" /> Launch Simulation Arena
            </Button>
          </div>
        </div>

        {scenario.safety_disclaimer && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-800 dark:text-amber-300 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{scenario.safety_disclaimer}</span>
          </div>
        )}
      </Card>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-6 space-y-4">
          <h2 className="font-semibold text-base flex items-center gap-2">
            <Target className="h-4 w-4 text-electric-500" /> Learning Objectives
          </h2>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
            {scenario.learning_objectives.map((obj) => (
              <li key={obj} className="flex gap-2">
                <span className="text-electric-500 font-bold">•</span>
                <span>{obj}</span>
              </li>
            ))}
          </ul>
          <div className="pt-4 border-t">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3 flex items-center gap-1.5">
              <GitBranch className="h-3.5 w-3.5" /> Potential Outcome Branches
            </h3>
            <div className="space-y-2">
              {scenario.branching_blueprint.map((b) => (
                <div key={b.branch_id} className="rounded-xl border p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{b.label}</span>
                    <Badge variant={b.outcome_type === "exemplary" ? "success" : b.outcome_type === "escalated" ? "danger" : "warning"}>
                      {b.outcome_type}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">{b.narrative_summary}</p>
                </div>
              ))}
            </div>
          </div>
        </Card>

        <Card className="p-6 space-y-4">
          <h2 className="font-semibold text-base flex items-center gap-2">
            <Users className="h-4 w-4 text-violetaccent-500" /> Virtual Stakeholders ({scenario.characters.length})
          </h2>
          <div className="space-y-3">
            {scenario.characters.map((ch) => (
              <div key={ch.character_key} className="rounded-xl border p-4 flex items-start gap-3">
                <div
                  className="h-10 w-10 rounded-full text-white text-xs font-bold flex items-center justify-center shrink-0"
                  style={{ backgroundColor: ch.avatar_color || "#3B82F6" }}
                >
                  {initials(ch.name)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-semibold text-sm">{ch.name}</div>
                    <Badge variant="neutral">{ch.emotional_state}</Badge>
                  </div>
                  <div className="text-xs text-electric-500 font-medium">{ch.role}</div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{ch.personality}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}