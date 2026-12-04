const LABELS: Record<string, { text: string; classes: string }> = {
  verified_game_data: {
    text: 'Verified Data',
    classes: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  },
  user_provided: {
    text: 'User Supplied',
    classes: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  },
  calculated_estimate: {
    text: 'Calculated Estimate',
    classes: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  },
  ai_generated_suggestion: {
    text: 'AI Suggestion',
    classes: 'bg-purple-500/15 text-purple-300 border-purple-500/30',
  },
  historical_evidence: {
    text: 'Historical Evidence',
    classes: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  },
  manual_override: {
    text: 'Manual Override',
    classes: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  },
  heuristic_estimate: {
    text: 'Heuristic Estimate',
    classes: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  },
};

export function ProvenanceBadge({ source }: { source: string }) {
  const cfg = LABELS[source] ?? {
    text: source,
    classes: 'bg-slate-700/40 text-slate-300 border-slate-600',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border ${cfg.classes}`}>
      {cfg.text}
    </span>
  );
}
