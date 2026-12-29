import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Clock, Eye, Play, Search, Sparkles, Users } from "lucide-react";
import { Badge, Button, Card, EmptyState, Input, Select, Skeleton } from "@/components/ui";
import { api, getApiErrorMessage } from "@/services/api";
import { useToast } from "@/components/ui/Toast";
import type { Category, ScenarioSummary } from "@/types";
import { difficultyBadgeVariant } from "@/utils/cn";

export function MarketplacePage() {
  const navigate = useNavigate();
  const { push } = useToast();
  const [categories, setCategories] = useState<Category[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [loading, setLoading] = useState(true);
  const [startingId, setStartingId] = useState<string | null>(null);

  useEffect(() => {
    api.get<Category[]>("/scenarios/categories").then((res) => setCategories(res.data));
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (category !== "all") params.set("category", category);
    if (difficulty !== "all") params.set("difficulty", difficulty);
    api
      .get<ScenarioSummary[]>(`/scenarios?${params.toString()}`)
      .then((res) => setScenarios(res.data))
      .finally(() => setLoading(false));
  }, [search, category, difficulty]);

  const handleStart = async (scenarioId: string) => {
    setStartingId(scenarioId);
    try {
      const { data } = await api.post("/simulations/start", { scenario_id: scenarioId, adaptive_enabled: true });
      navigate(`/simulations/${data.id}`);
    } catch (err) {
      push(getApiErrorMessage(err, "Unable to start simulation."), "error");
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Scenario Marketplace</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Explore interactive training scenarios across 8 domains or generate a custom simulation.
          </p>
        </div>
        <Button variant="secondary" onClick={() => navigate("/scenarios/new")}>
          <Sparkles className="h-4 w-4" /> Custom Scenario Builder
        </Button>
      </div>

      <Card className="p-4 grid sm:grid-cols-4 gap-3">
        <div className="sm:col-span-2 relative">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <Input
            placeholder="Search scenarios, industries, or topics..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="all">All Categories</option>
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>{c.name}</option>
          ))}
        </Select>
        <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="all">All Difficulties</option>
          <option value="Beginner">Beginner</option>
          <option value="Intermediate">Intermediate</option>
          <option value="Advanced">Advanced</option>
          <option value="Expert">Expert</option>
        </Select>
      </Card>

      {loading ? (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-64" />)}
        </div>
      ) : scenarios.length === 0 ? (
        <EmptyState
          icon={<Search className="h-6 w-6" />}
          title="No matching scenarios"
          description="Try broadening your filters or generate a brand-new scenario tailored to your objectives."
          action={<Button onClick={() => navigate("/scenarios/new")}>Generate Custom Scenario</Button>}
        />
      ) : (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {scenarios.map((sc) => (
            <Card key={sc.id} className="p-5 flex flex-col gap-4 hover:border-electric-500/40 transition-colors">
              <div className="flex items-start justify-between gap-2">
                <Badge variant={difficultyBadgeVariant(sc.difficulty)}>{sc.difficulty}</Badge>
                {sc.is_featured && <Badge variant="violet">Featured</Badge>}
              </div>
              <div className="space-y-1.5 flex-1">
                <div className="text-[11px] uppercase tracking-wider font-medium text-electric-600 dark:text-electric-400">
                  {sc.category_name}
                </div>
                <h3 className="font-bold text-lg text-slate-900 dark:text-white leading-snug">{sc.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 line-clamp-3">{sc.description}</p>
              </div>
              <div className="flex items-center gap-4 text-xs text-slate-500">
                <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {sc.estimated_minutes}m</span>
                <span className="inline-flex items-center gap-1"><Users className="h-3.5 w-3.5" /> {sc.character_count} characters</span>
              </div>
              <div className="flex gap-2 pt-2 border-t">
                <Button variant="outline" size="sm" className="flex-1" onClick={() => navigate(`/scenarios/${sc.id}`)}>
                  <Eye className="h-3.5 w-3.5" /> Preview
                </Button>
                <Button size="sm" className="flex-1" loading={startingId === sc.id} onClick={() => handleStart(sc.id)}>
                  <Play className="h-3.5 w-3.5" /> Start
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}