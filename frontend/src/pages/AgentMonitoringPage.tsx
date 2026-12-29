import React, { useEffect, useState } from "react";
import { ArrowRight, Bot, CheckCircle2, Cpu, RefreshCw, ShieldCheck, Wrench } from "lucide-react";
import { Badge, Button, Card, ModeBadge, Skeleton } from "@/components/ui";
import { api } from "@/services/api";
import type { AgentExecutionLog } from "@/types";

interface AgentStatusResponse {
  llm_mode: string;
  gemini_model: string;
  max_agent_retries: number;
  total_executions: number;
  validation_failures: number;
  total_tokens: number;
  avg_duration_ms: number;
  mcp_readonly_tools: Array<{ name: string; permission: string; description: string }>;
  recent_executions: AgentExecutionLog[];
}

interface Topology {
  [key: string]: {
    name: string;
    nodes: Array<{ id: string; label: string; role: string }>;
    edges: Array<{ from: string; to: string; condition?: string }>;
  };
}

export function AgentMonitoringPage() {
  const [status, setStatus] = useState<AgentStatusResponse | null>(null);
  const [topology, setTopology] = useState<Topology | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    setRefreshing(true);
    try {
      const [sRes, tRes] = await Promise.all([
        api.get<AgentStatusResponse>("/agents/status"),
        api.get<Topology>("/agents/workflow"),
      ]);
      setStatus(sRes.data);
      setTopology(tRes.data);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (!status || !topology) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Bot className="h-6 w-6 text-electric-500" /> Agent Monitoring Dashboard
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Visual LangGraph workflow topology, execution summaries, tool invocations, retries, and token accounting.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <ModeBadge mode={status.llm_mode} />
          <Button size="sm" variant="outline" loading={refreshing} onClick={load}>
            <RefreshCw className="h-4 w-4" /> Refresh
          </Button>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="text-xs text-slate-500">Total Agent Executions</div>
          <div className="text-2xl font-bold mt-1">{status.total_executions}</div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-slate-500">Avg Execution Duration</div>
          <div className="text-2xl font-bold mt-1">{status.avg_duration_ms} ms</div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-slate-500">Total Tokens Accounted</div>
          <div className="text-2xl font-bold mt-1">{status.total_tokens.toLocaleString()}</div>
        </Card>
        <Card className="p-5">
          <div className="text-xs text-slate-500">Max Critic Retries</div>
          <div className="text-2xl font-bold mt-1">{status.max_agent_retries}</div>
        </Card>
      </div>

      {/* Visual LangGraph Topology */}
      <div className="space-y-4">
        {Object.values(topology).map((wf) => (
          <Card key={wf.name} className="p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-base flex items-center gap-2">
                <Cpu className="h-4 w-4 text-violetaccent-500" /> {wf.name}
              </h2>
              <Badge variant="info">{wf.nodes.length} LangGraph nodes</Badge>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {wf.nodes.map((node, idx) => (
                <React.Fragment key={node.id}>
                  <div className="rounded-xl border border-electric-500/30 bg-electric-500/5 px-3 py-2.5 min-w-[160px]">
                    <div className="text-xs font-bold text-slate-900 dark:text-white">{node.label}</div>
                    <div className="text-[11px] text-slate-500">{node.role}</div>
                  </div>
                  {idx < wf.nodes.length - 1 && (
                    <ArrowRight className="h-4 w-4 text-slate-400 shrink-0 hidden sm:block" />
                  )}
                </React.Fragment>
              ))}
            </div>
          </Card>
        ))}
      </div>

      {/* Read-only MCP tool manifest */}
      <Card className="p-6 space-y-3">
        <h2 className="font-semibold text-base flex items-center gap-2">
          <Wrench className="h-4 w-4 text-emerald-500" /> Authorized Agent Tool Boundaries
        </h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {status.mcp_readonly_tools.map((t) => (
            <div key={t.name} className="rounded-xl border p-3 text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <code className="font-mono font-semibold text-electric-600 dark:text-electric-400">{t.name}</code>
                <Badge variant="success">{t.permission}</Badge>
              </div>
              <p className="text-slate-500">{t.description}</p>
            </div>
          ))}
        </div>
      </Card>

      {/* Execution Logs */}
      <Card className="p-6 overflow-x-auto">
        <h2 className="font-semibold text-base mb-4 flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-electric-500" /> Recent Execution Summaries (No Chain-of-Thought Exposed)
        </h2>
        <table className="w-full text-xs">
          <thead className="text-left text-slate-500 border-b">
            <tr>
              <th className="py-2 pr-3">Agent</th>
              <th className="py-2 pr-3">Workflow</th>
              <th className="py-2 pr-3">Turn</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2 pr-3">Validation</th>
              <th className="py-2 pr-3">Retries</th>
              <th className="py-2 pr-3">Duration</th>
              <th className="py-2 pr-3">Tokens</th>
              <th className="py-2">Summary</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {status.recent_executions.map((log) => (
              <tr key={log.id}>
                <td className="py-2.5 pr-3 font-semibold whitespace-nowrap">{log.agent_name}</td>
                <td className="py-2.5 pr-3 text-slate-500">{log.workflow_name}</td>
                <td className="py-2.5 pr-3">T{log.turn_number}</td>
                <td className="py-2.5 pr-3 capitalize">{log.status}</td>
                <td className="py-2.5 pr-3">
                  {log.validation_passed ? (
                    <Badge variant="success"><CheckCircle2 className="h-3 w-3 mr-1" /> Pass</Badge>
                  ) : (
                    <Badge variant="danger">Retry</Badge>
                  )}
                </td>
                <td className="py-2.5 pr-3">{log.retry_count}</td>
                <td className="py-2.5 pr-3">{log.duration_ms}ms</td>
                <td className="py-2.5 pr-3">{log.tokens_input + log.tokens_output}</td>
                <td className="py-2.5 text-slate-600 dark:text-slate-300 max-w-sm">{log.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}