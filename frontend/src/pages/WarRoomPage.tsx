import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, BrainCircuit, Send, ShieldCheck } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ProvenanceBadge } from '../components/ProvenanceBadge';
import { useAuth } from '../context/AuthContext';
import type { WarRoomAnalyzeResponse, WarRoomOverview } from '../types';

export function WarRoomPage() {
  const { activeWarId } = useAuth();
  const [overview, setOverview] = useState<WarRoomOverview | null>(null);
  const [analysis, setAnalysis] = useState<WarRoomAnalyzeResponse | null>(null);
  const [focusQuestion, setFocusQuestion] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    if (!activeWarId) return;
    try {
      const ov = await apiRequest<WarRoomOverview>(`/api/v1/wars/${activeWarId}/war-room/overview`);
      setOverview(ov);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load war room overview');
    }
  }, [activeWarId]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const handleAnalyze = async () => {
    if (!activeWarId) return;
    setAnalyzing(true);
    setError(null);
    try {
      const res = await apiRequest<WarRoomAnalyzeResponse>(`/api/v1/wars/${activeWarId}/war-room/analyze`, {
        method: 'POST',
        body: JSON.stringify({ focus_question: focusQuestion.trim() || null }),
      });
      setAnalysis(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI War Room analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  if (!activeWarId) {
    return (
      <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center text-slate-400">
        Select or create a war on the Dashboard to open the AI War Room.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">AI War Room</h1>
        <p className="text-sm text-slate-400">
          6-Agent LangGraph &amp; Gemini command center with explicit data provenance.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {overview && (
        <>
          {!overview.ai_configured && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 flex items-start gap-3 text-sm text-amber-200">
              <AlertCircle className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <strong>GEMINI_API_KEY not configured on backend.</strong> Deterministic War Room metrics and
                non-AI modules remain fully functional. Add <code>GEMINI_API_KEY</code> to <code>.env</code> to
                enable live 6-agent Gemini synthesis.
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Stars Earned</div>
              <div className="mt-1 text-2xl font-bold text-amber-400">
                {overview.stars_earned} / {overview.max_possible_stars}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Attacks Remaining</div>
              <div className="mt-1 text-2xl font-bold text-slate-100">
                {overview.attacks_remaining} / {overview.total_attacks_possible}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Scouting Coverage</div>
              <div className="mt-1 text-2xl font-bold text-sky-400">{overview.scouting_coverage_pct}%</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Planned Assignments</div>
              <div className="mt-1 text-2xl font-bold text-emerald-400">{overview.planned_assignments_count}</div>
            </div>
          </div>
        </>
      )}

      {/* Command Prompt */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <label htmlFor="war-room-question" className="block text-sm font-medium text-slate-200">
          Run 6-Agent Strategic War Analysis
        </label>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            id="war-room-question"
            type="text"
            placeholder="Optional focus question (e.g., How should we handle enemy #1 and #2?)"
            value={focusQuestion}
            onChange={(e) => setFocusQuestion(e.target.value)}
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
          />
          <button
            type="button"
            onClick={handleAnalyze}
            disabled={analyzing}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-purple-600 px-5 py-2 text-sm font-semibold text-white hover:bg-purple-500 disabled:opacity-50"
          >
            <BrainCircuit className="h-4 w-4" />
            {analyzing ? 'Orchestrating 6 Agents...' : 'Analyze War Room'}
            <Send className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Analysis Output */}
      {analysis && (
        <div className="space-y-6">
          {analysis.error_message && (
            <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
              {analysis.error_message}
            </div>
          )}

          {/* Coordinator Brief */}
          <div className="rounded-xl border border-purple-500/30 bg-slate-900/80 p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-purple-300 flex items-center gap-2">
                <ShieldCheck className="h-5 w-5" /> Strategic Coordinator Brief
              </h2>
              <span className="text-xs text-slate-400">Model: {analysis.model_used}</span>
            </div>
            <p className="text-sm text-slate-200">{analysis.coordinator_summary.executive_brief}</p>
            <div className="text-xs text-slate-400">{analysis.coordinator_summary.confidence_note}</div>

            {analysis.coordinator_summary.immediate_next_actions.length > 0 && (
              <ul className="list-disc list-inside text-sm text-slate-300 space-y-1">
                {analysis.coordinator_summary.immediate_next_actions.map((act, idx) => (
                  <li key={idx}>{act}</li>
                ))}
              </ul>
            )}

            {analysis.coordinator_summary.provenance_items.length > 0 && (
              <div className="pt-2 border-t border-slate-800 space-y-1.5">
                <div className="text-xs font-medium text-slate-400">Data Provenance</div>
                {analysis.coordinator_summary.provenance_items.map((item, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-xs text-slate-300">
                    <ProvenanceBadge source={item.source_type} />
                    <span>{item.claim}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* 5 Specialist Agent Panels */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-2">
              <h3 className="text-sm font-semibold text-amber-300">1. War Analysis Agent</h3>
              <div className="text-xs text-slate-400">
                Readiness: {analysis.war_analysis.roster_readiness_score}% · Remaining Attacks: {analysis.war_analysis.remaining_attacks_total}
              </div>
              <p className="text-sm text-slate-200">{analysis.war_analysis.situation_summary}</p>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-2">
              <h3 className="text-sm font-semibold text-rose-300">2. Opponent Analysis Agent</h3>
              <div className="text-xs text-slate-400">
                Scouting Coverage: {analysis.opponent_analysis.scouting_coverage_pct}%
              </div>
              {analysis.opponent_analysis.top_threats.map((t) => (
                <div key={t.opponent_position} className="text-xs text-slate-300 border-l-2 border-rose-500/50 pl-2">
                  <strong>#{t.opponent_position} {t.opponent_name}</strong> ({t.threat_level}): {t.recommended_approach}
                </div>
              ))}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-2">
              <h3 className="text-sm font-semibold text-sky-300">3. Allocation Recommendation Agent</h3>
              <p className="text-sm text-slate-200">{analysis.allocation_review.allocation_assessment}</p>
              {analysis.allocation_review.risk_flags.map((f, i) => (
                <div key={i} className="text-xs text-amber-300">• {f}</div>
              ))}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-2">
              <h3 className="text-sm font-semibold text-emerald-300">4. Attack Strategy &amp; 5. Performance Agents</h3>
              <p className="text-sm text-slate-200">{analysis.performance_evaluation.evidence_summary}</p>
              {analysis.strategy_guidance.execution_warnings.map((w, i) => (
                <div key={i} className="text-xs text-slate-400">• {w}</div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
