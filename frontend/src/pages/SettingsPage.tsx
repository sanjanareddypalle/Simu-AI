import React, { useState } from "react";
import { Moon, Settings as SettingsIcon, Sun } from "lucide-react";
import { Button, Card, ModeBadge } from "@/components/ui";
import { api, getApiErrorMessage } from "@/services/api";
import { useAuth } from "@/store/AuthContext";
import { useTheme } from "@/store/ThemeContext";
import { useToast } from "@/components/ui/Toast";

export function SettingsPage() {
  const { user, refreshUser, llmMode, llmModel } = useAuth();
  const { theme, setTheme } = useTheme();
  const { push } = useToast();
  const [adaptive, setAdaptive] = useState(user?.adaptive_difficulty_enabled ?? true);
  const [hints, setHints] = useState(user?.hints_enabled ?? true);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.patch("/auth/me", {
        adaptive_difficulty_enabled: adaptive,
        hints_enabled: hints,
        preferred_theme: theme,
      });
      await refreshUser();
      push("Simulation preferences saved.", "success");
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><SettingsIcon className="h-6 w-6 text-electric-500" /> Platform Settings</h1>
        <p className="text-sm text-slate-500">Configure appearance, adaptive difficulty defaults, and inspect LLM engine mode.</p>
      </div>

      <Card className="p-6 space-y-5">
        <div className="flex items-center justify-between border-b pb-4">
          <div>
            <div className="font-semibold text-sm">Active AI Engine Mode</div>
            <div className="text-xs text-slate-500 font-mono mt-0.5">{llmModel}</div>
          </div>
          <ModeBadge mode={llmMode} />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <div className="font-medium text-sm">Appearance Theme</div>
            <div className="text-xs text-slate-500">Switch between Dark Navy and Crisp Light enterprise themes.</div>
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant={theme === "light" ? "primary" : "outline"} onClick={() => setTheme("light")}>
              <Sun className="h-4 w-4" /> Light
            </Button>
            <Button size="sm" variant={theme === "dark" ? "primary" : "outline"} onClick={() => setTheme("dark")}>
              <Moon className="h-4 w-4" /> Dark
            </Button>
          </div>
        </div>

        <label className="flex items-center justify-between gap-4 cursor-pointer pt-3 border-t">
          <div>
            <div className="font-medium text-sm">Automatic Adaptive Difficulty</div>
            <div className="text-xs text-slate-500">Adjust difficulty using rolling averages and cooldown rules.</div>
          </div>
          <input type="checkbox" checked={adaptive} onChange={(e) => setAdaptive(e.target.checked)} className="h-4 w-4" />
        </label>

        <label className="flex items-center justify-between gap-4 cursor-pointer pt-3 border-t">
          <div>
            <div className="font-medium text-sm">Coaching Hints Enabled</div>
            <div className="text-xs text-slate-500">Allow optional hints during challenging turns.</div>
          </div>
          <input type="checkbox" checked={hints} onChange={(e) => setHints(e.target.checked)} className="h-4 w-4" />
        </label>

        <Button onClick={handleSave} loading={saving}>Save Preferences</Button>
      </Card>
    </div>
  );
}