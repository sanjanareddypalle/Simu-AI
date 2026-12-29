import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bot, Play, RefreshCw, Sparkles, Users } from "lucide-react";
import { Badge, Button, Card, Input, ModeBadge, Select, Textarea } from "@/components/ui";
import { api, getApiErrorMessage } from "@/services/api";
import { useToast } from "@/components/ui/Toast";
import type { Category, ScenarioDetail } from "@/types";

export function ScenarioBuilderPage() {
  const navigate = useNavigate();
  const { push } = useToast();
  const [categories, setCategories] = useState<Category[]>([]);
  const [form, setForm] = useState({
    category_slug: "cybersecurity-incident-response",
    title: "",
    industry: "Enterprise Technology",
    difficulty: "Intermediate",
    num_characters: 4,
    estimated_minutes: 20,
    max_turns: 8,
    learning_objectives: "",
    context: "",
    constraints: "Fictional organization and simulated data only.",
  });
  const [generating, setGenerating] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [generated, setGenerated] = useState<ScenarioDetail | null>(null);

  useEffect(() => {
    api.get<Category[]>("/scenarios/categories").then((res) => setCategories(res.data));
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const objectives = form.learning_objectives
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      const { data } = await api.post<ScenarioDetail>("/scenarios/generate", {
        ...form,
        title: form.title.trim() || undefined,
        learning_objectives: objectives,
      });
      setGenerated(data);
      push("Scenario generated and validated by Critic Agent!", "success");
    } catch (err) {
      push(getApiErrorMessage(err, "Scenario generation failed."), "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleRegenerate = async () => {
    if (!generated) return;
    setRegenerating(true);
    try {
      const { data } = await api.post<ScenarioDetail>(`/scenarios/${generated.id}/regenerate`, {
        feedback: "Increase stakeholder tension and refine branching consequences.",
        difficulty: form.difficulty,
      });
      setGenerated(data);
      push(`Scenario regenerated (v${data.version})`, "success");
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    } finally {
      setRegenerating(false);
    }
  };

  const handleStart = async () => {
    if (!generated) return;
    try {
      const { data } = await api.post("/simulations/start", { scenario_id: generated.id });
      navigate(`/simulations/${data.id}`);
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Scenario Builder</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Configure domain requirements and invoke the multi-agent Scenario Generation LangGraph workflow.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-6">
          <form onSubmit={handleGenerate} className="space-y-4">
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-xs font-medium">Simulation Category</label>
                <Select value={form.category_slug} onChange={(e) => setForm({ ...form, category_slug: e.target.value })}>
                  {categories.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
                </Select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium">Difficulty Level</label>
                <Select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
                  <option value="Beginner">Beginner</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Advanced">Advanced</option>
                  <option value="Expert">Expert</option>
                </Select>
              </div>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium">Scenario Title (optional — AI suggests one if blank)</label>
              <Input
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Midnight Finance Portal Anomaly"
              />
            </div>

            <div className="grid sm:grid-cols-3 gap-3">
              <div className="space-y-1">
                <label className="text-xs font-medium">Industry</label>
                <Input value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium">Characters (2–6)</label>
                <Input
                  type="number" min={2} max={6}
                  value={form.num_characters}
                  onChange={(e) => setForm({ ...form, num_characters: Number(e.target.value) })}
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium">Max Turns (3–20)</label>
                <Input
                  type="number" min={3} max={20}
                  value={form.max_turns}
                  onChange={(e) => setForm({ ...form, max_turns: Number(e.target.value) })}
                />
              </div>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium">Learning Objectives (one per line, optional)</label>
              <Textarea
                rows={3}
                value={form.learning_objectives}
                onChange={(e) => setForm({ ...form, learning_objectives: e.target.value })}
                placeholder={"Recognize suspicious activity\nPreserve evidence logs\nCommunicate clearly with leadership"}
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium">Scenario Context &amp; Constraints</label>
              <Textarea
                rows={3}
                value={form.context}
                onChange={(e) => setForm({ ...form, context: e.target.value })}
                placeholder="Describe any custom operational constraints or events to weave in..."
              />
            </div>

            <Button type="submit" className="w-full" size="lg" loading={generating}>
              <Sparkles className="h-4 w-4" /> Generate Scenario with Multi-Agent Workflow
            </Button>
          </form>
        </Card>

        <Card className="p-6 flex flex-col gap-4">
          {!generated ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center py-12 space-y-3 text-slate-500">
              <Bot className="h-10 w-10 text-electric-500" />
              <div className="font-semibold text-slate-900 dark:text-white">Ready to orchestrate Workflow A</div>
              <p className="text-sm max-w-sm">
                Supervisor, Scenario Planning, Character Generation, Environment Initialization, and Critic agents
                collaborate to produce your validated simulation blueprint.
              </p>
            </div>
          ) : (
            <>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <ModeBadge mode={generated.generation_mode} />
                    <Badge variant="info">v{generated.version}</Badge>
                    <Badge variant="success">{generated.difficulty}</Badge>
                  </div>
                  <h2 className="text-xl font-bold">{generated.title}</h2>
                </div>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-300">{generated.description}</p>
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">Learning Objectives</h3>
                <ul className="space-y-1 text-sm">
                  {generated.learning_objectives.map((o) => (
                    <li key={o} className="flex gap-2"><span className="text-electric-500">•</span><span>{o}</span></li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1">
                  <Users className="h-3.5 w-3.5" /> Generated Characters ({generated.characters.length})
                </h3>
                <div className="grid sm:grid-cols-2 gap-2">
                  {generated.characters.map((ch) => (
                    <div key={ch.character_key} className="p-2.5 rounded-xl border text-xs">
                      <div className="font-semibold text-slate-900 dark:text-white">{ch.name}</div>
                      <div className="text-electric-500">{ch.role}</div>
                      <div className="text-slate-500 mt-1 capitalize">Mood: {ch.emotional_state}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="flex gap-2 mt-auto pt-4 border-t">
                <Button variant="outline" onClick={handleRegenerate} loading={regenerating}>
                  <RefreshCw className="h-4 w-4" /> Regenerate
                </Button>
                <Button className="flex-1" onClick={handleStart}>
                  <Play className="h-4 w-4" /> Launch Simulation
                </Button>
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}