import { useEffect, useState } from 'react';
import { Server, ShieldCheck, Sparkles } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { SystemStatus } from '../types';

export function SettingsPage() {
  const { refreshWars, setActiveWarId } = useAuth();
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<SystemStatus>('/api/v1/settings/status')
      .then(setStatus)
      .catch((e) => setErr(e instanceof Error ? e.message : 'Failed to load settings'));
  }, []);

  const handleSeed = async () => {
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<{ message: string; war_id?: number }>('/api/v1/settings/seed-sample', {
        method: 'POST',
      });
      await refreshWars();
      if (res.war_id) setActiveWarId(res.war_id);
      setMsg(res.message);
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'Failed to seed sample data');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">System Settings &amp; Security</h1>
        <p className="text-sm text-slate-400">
          Backend configuration status. API keys are kept strictly server-side and never exposed to the browser.
        </p>
      </div>

      {err && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{err}</div>}
      {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-300">{msg}</div>}

      {status && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <Server className="h-4 w-4 text-amber-400" /> Backend Runtime Status
          </h2>
          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <dt className="text-xs text-slate-400">Environment</dt>
              <dd className="font-medium text-slate-100 mt-0.5 capitalize">{status.environment}</dd>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <dt className="text-xs text-slate-400">Database Backend</dt>
              <dd className="font-medium text-slate-100 mt-0.5 uppercase">{status.database_backend}</dd>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <dt className="text-xs text-slate-400">AI Provider &amp; Model</dt>
              <dd className="font-medium text-slate-100 mt-0.5">
                {status.ai_provider} ({status.ai_model})
              </dd>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <dt className="text-xs text-slate-400">Gemini API Key Status</dt>
              <dd className={`font-medium mt-0.5 flex items-center gap-1.5 ${status.ai_configured ? 'text-emerald-400' : 'text-amber-400'}`}>
                <ShieldCheck className="h-4 w-4" />
                {status.ai_configured ? 'Configured on Backend' : 'Not Configured (Non-AI mode active)'}
              </dd>
            </div>
          </dl>
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <h2 className="text-base font-semibold text-slate-100">Development Sample Data</h2>
        <p className="text-sm text-slate-400">
          Populate a clearly labeled sample clan, 5-player roster, war, and 5 enemy bases for local testing.
        </p>
        <button
          type="button"
          onClick={handleSeed}
          className="inline-flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-sm font-medium text-amber-300 hover:bg-amber-500/20"
        >
          <Sparkles className="h-4 w-4" /> Seed Sample War Data
        </button>
      </div>
    </div>
  );
}
