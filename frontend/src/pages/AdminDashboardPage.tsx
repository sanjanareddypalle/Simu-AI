import React, { useEffect, useState } from "react";
import { RefreshCw, Shield, Users } from "lucide-react";
import { Badge, Button, Card, ModeBadge, Skeleton } from "@/components/ui";
import { api, getApiErrorMessage } from "@/services/api";
import { useToast } from "@/components/ui/Toast";
import { formatDate } from "@/utils/cn";

interface AdminOverview {
  system_health: string;
  database_backend: string;
  llm_mode: string;
  gemini_model: string;
  total_users: number;
  total_scenarios: number;
  total_sessions: number;
  total_agent_executions: number;
  total_tokens_used: number;
  moderation_events: number;
}

interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  roles: string[];
  created_at: string;
}

interface AuditEntry {
  id: string;
  action: string;
  resource_type: string;
  severity: string;
  created_at: string;
}

export function AdminDashboardPage() {
  const { push } = useToast();
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [logs, setLogs] = useState<AuditEntry[]>([]);

  const load = async () => {
    const [o, u, l] = await Promise.all([
      api.get<AdminOverview>("/admin/overview"),
      api.get<AdminUser[]>("/admin/users"),
      api.get<AuditEntry[]>("/admin/logs"),
    ]);
    setOverview(o.data);
    setUsers(u.data);
    setLogs(l.data);
  };

  useEffect(() => {
    load().catch((err) => push(getApiErrorMessage(err), "error"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const toggleActive = async (u: AdminUser) => {
    try {
      await api.patch(`/admin/users/${u.id}/roles`, { roles: u.roles, is_active: !u.is_active });
      push(`User ${!u.is_active ? "activated" : "deactivated"}.`, "success");
      await load();
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    }
  };

  if (!overview) return <Skeleton className="h-96" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Shield className="h-6 w-6 text-electric-500" /> Admin Portal
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Platform health, user &amp; role management, token telemetry, moderation, and audit logs.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <ModeBadge mode={overview.llm_mode} />
          <Badge variant="success">Health: {overview.system_health}</Badge>
          <Button size="sm" variant="outline" onClick={() => load()}><RefreshCw className="h-4 w-4" /> Refresh</Button>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5"><div className="text-xs text-slate-500">Users / Scenarios</div><div className="text-2xl font-bold mt-1">{overview.total_users} / {overview.total_scenarios}</div></Card>
        <Card className="p-5"><div className="text-xs text-slate-500">Database Backend</div><div className="text-2xl font-bold mt-1 uppercase">{overview.database_backend}</div></Card>
        <Card className="p-5"><div className="text-xs text-slate-500">Agent Executions</div><div className="text-2xl font-bold mt-1">{overview.total_agent_executions}</div></Card>
        <Card className="p-5"><div className="text-xs text-slate-500">Moderation Alerts</div><div className="text-2xl font-bold mt-1 text-amber-500">{overview.moderation_events}</div></Card>
      </div>

      <Card className="p-6 overflow-x-auto">
        <h2 className="font-semibold text-base mb-4 flex items-center gap-2">
          <Users className="h-4 w-4 text-electric-500" /> User &amp; Role Management
        </h2>
        <table className="w-full text-sm">
          <thead className="text-left text-xs text-slate-500 border-b">
            <tr><th className="py-2 pr-4">Name</th><th className="py-2 pr-4">Email</th><th className="py-2 pr-4">Roles</th><th className="py-2 pr-4">Status</th><th className="py-2 pr-4">Created</th><th className="py-2 text-right">Action</th></tr>
          </thead>
          <tbody className="divide-y">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                <td className="py-2.5 pr-4 text-slate-500">{u.email}</td>
                <td className="py-2.5 pr-4 space-x-1">{u.roles.map((r) => <Badge key={r} variant="violet">{r}</Badge>)}</td>
                <td className="py-2.5 pr-4"><Badge variant={u.is_active ? "success" : "danger"}>{u.is_active ? "Active" : "Disabled"}</Badge></td>
                <td className="py-2.5 pr-4 text-xs text-slate-500">{formatDate(u.created_at)}</td>
                <td className="py-2.5 text-right">
                  <Button size="sm" variant="outline" onClick={() => toggleActive(u)}>
                    {u.is_active ? "Deactivate" : "Activate"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card className="p-6 overflow-x-auto">
        <h2 className="font-semibold text-base mb-4">Audit &amp; Security Log</h2>
        <table className="w-full text-xs">
          <thead className="text-left text-slate-500 border-b">
            <tr><th className="py-2 pr-4">Action</th><th className="py-2 pr-4">Resource</th><th className="py-2 pr-4">Severity</th><th className="py-2">Timestamp</th></tr>
          </thead>
          <tbody className="divide-y">
            {logs.slice(0, 20).map((log) => (
              <tr key={log.id}>
                <td className="py-2 pr-4 font-mono">{log.action}</td>
                <td className="py-2 pr-4 text-slate-500">{log.resource_type}</td>
                <td className="py-2 pr-4"><Badge variant={log.severity === "warning" ? "warning" : log.severity === "critical" ? "danger" : "info"}>{log.severity}</Badge></td>
                <td className="py-2 text-slate-500">{formatDate(log.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}