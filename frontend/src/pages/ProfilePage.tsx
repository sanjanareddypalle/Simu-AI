import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trash2, User as UserIcon } from "lucide-react";
import { Badge, Button, Card, ConfirmDialog, Input } from "@/components/ui";
import { api, getApiErrorMessage, tokenStorage } from "@/services/api";
import { useAuth } from "@/store/AuthContext";
import { useToast } from "@/components/ui/Toast";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { push } = useToast();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.patch("/auth/me", { full_name: fullName, organization, job_title: jobTitle });
      await refreshUser();
      push("Profile updated.", "success");
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    setConfirmDelete(false);
    try {
      await api.delete("/auth/me");
      tokenStorage.clear();
      push("Account deleted.", "info");
      navigate("/");
    } catch (err) {
      push(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2"><UserIcon className="h-6 w-6 text-electric-500" /> User Profile</h1>
        <p className="text-sm text-slate-500">Manage your identity, organization details, and data privacy controls.</p>
      </div>

      <Card className="p-6 space-y-4">
        <div className="flex items-center justify-between border-b pb-4">
          <div>
            <div className="font-semibold">{user?.email}</div>
            <div className="flex gap-1.5 mt-1">{user?.roles.map((r) => <Badge key={r} variant="violet">{r}</Badge>)}</div>
          </div>
        </div>
        <form onSubmit={handleSave} className="space-y-4">
          <div className="space-y-1"><label className="text-xs font-medium">Full Name</label><Input value={fullName} onChange={(e) => setFullName(e.target.value)} /></div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-1"><label className="text-xs font-medium">Organization</label><Input value={organization} onChange={(e) => setOrganization(e.target.value)} /></div>
            <div className="space-y-1"><label className="text-xs font-medium">Job Title</label><Input value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} /></div>
          </div>
          <Button type="submit" loading={saving}>Save Changes</Button>
        </form>
      </Card>

      <Card className="p-6 border-rose-500/30 space-y-3">
        <h2 className="font-semibold text-sm text-rose-600 dark:text-rose-400">Danger Zone — Data Deletion</h2>
        <p className="text-xs text-slate-500">Permanently remove your account, simulation history, and memory records.</p>
        <Button variant="danger" size="sm" onClick={() => setConfirmDelete(true)}><Trash2 className="h-4 w-4" /> Delete Account</Button>
      </Card>

      <ConfirmDialog
        open={confirmDelete}
        danger
        title="Delete your account?"
        description="This permanently removes your profile, simulations, reports, and persistent memory."
        confirmLabel="Permanently Delete"
        onConfirm={handleDeleteAccount}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}