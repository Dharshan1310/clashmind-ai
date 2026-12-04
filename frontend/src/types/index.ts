export interface User {
  id: number;
  username: string;
  email: string;
  role: 'leader' | 'co-leader' | 'member';
  is_active: boolean;
  created_at: string;
}

export interface Clan {
  id: number;
  name: string;
  tag: string;
  clan_level: number;
  description?: string | null;
  created_at: string;
}

export interface Player {
  id: number;
  clan_id: number;
  name: string;
  player_tag: string;
  town_hall_level: number;
  experience_level: number;
  hero_strength_score: number;
  offense_score: number;
  war_opt_in: boolean;
  attacks_available: number;
  notes?: string | null;
}

export interface BaseScouting {
  id: number;
  opponent_id: number;
  layout_type: string;
  inferno_modes: string;
  eagle_artillery_exposed: boolean;
  scattershot_exposed: boolean;
  monolith_present: boolean;
  cc_troops_suspected?: string | null;
  key_threats_json: string[];
  weaknesses_json: string[];
  scouting_notes?: string | null;
  scouted_by?: string | null;
  updated_at: string;
}

export interface Opponent {
  id: number;
  war_id: number;
  map_position: number;
  name: string;
  base_tag?: string | null;
  town_hall_level: number;
  defensive_strength: number;
  difficulty_rating: number;
  strategic_value: number;
  stars_earned_against: number;
  best_destruction_pct: number;
  notes?: string | null;
  scouting?: BaseScouting | null;
}

export interface War {
  id: number;
  clan_id: number;
  opponent_clan_name: string;
  opponent_clan_tag?: string | null;
  war_size: number;
  attacks_per_member: number;
  status: 'planning' | 'active' | 'completed';
  risk_preference: 'conservative' | 'balanced' | 'aggressive';
  objective: 'maximize_stars' | 'maximize_win_prob' | 'safe_cleanup';
  created_at: string;
  updated_at: string;
}

export interface WarDetail extends War {
  clan: Clan;
  players: Player[];
  opponents: Opponent[];
}

export interface Assignment {
  id: number;
  war_id: number;
  optimization_run_id?: number | null;
  player_id: number;
  player_name?: string | null;
  player_th?: number | null;
  opponent_id: number;
  opponent_name?: string | null;
  opponent_position?: number | null;
  opponent_th?: number | null;
  attack_order: number;
  expected_stars: number;
  estimated_success_prob: number;
  prob_source: string;
  assignment_score: number;
  reasoning: string;
  is_manual_override: boolean;
  status: 'planned' | 'executed' | 'cancelled';
  created_at: string;
}

export interface OptimizationRun {
  id: number;
  war_id: number;
  solver_used: string;
  status: string;
  objective_mode: string;
  risk_preference: string;
  total_score: number;
  constraints_valid: boolean;
  constraint_notes_json: string[];
  unassigned_players_json: Array<{
    player_id: number;
    name: string;
    town_hall_level: number;
    remaining_attacks: number;
  }>;
  unassigned_targets_json: Array<{
    opponent_id: number;
    map_position: number;
    name: string;
    town_hall_level: number;
  }>;
  assignments: Assignment[];
  created_at: string;
}

export interface WarRoomOverview {
  war_id: number;
  opponent_clan_name: string;
  status: string;
  war_size: number;
  roster_count: number;
  opponents_count: number;
  attacks_remaining: number;
  total_attacks_possible: number;
  stars_earned: number;
  max_possible_stars: number;
  scouting_coverage_pct: number;
  planned_assignments_count: number;
  recorded_outcomes_count: number;
  ai_configured: boolean;
  ai_model: string;
}

export interface ProvenanceItem {
  claim: string;
  source_type: 'verified_game_data' | 'user_provided' | 'calculated_estimate' | 'ai_generated_suggestion';
}

export interface WarRoomAnalyzeResponse {
  war_id: number;
  ai_available: boolean;
  model_used: string;
  status: 'completed' | 'unavailable' | 'error';
  error_message?: string | null;
  war_analysis: {
    roster_readiness_score: number;
    remaining_attacks_total: number;
    key_strengths: string[];
    critical_gaps: string[];
    situation_summary: string;
  };
  opponent_analysis: {
    top_threats: Array<{
      opponent_position: number;
      opponent_name: string;
      threat_level: string;
      key_defenses: string[];
      recommended_approach: string;
    }>;
    scouting_coverage_pct: number;
    unscouted_priority_positions: number[];
  };
  allocation_review: {
    allocation_assessment: string;
    risk_flags: string[];
    suggested_adjustments: string[];
  };
  strategy_guidance: {
    priority_archetypes: string[];
    spell_and_siege_notes: string[];
    execution_warnings: string[];
  };
  performance_evaluation: {
    recorded_attacks_count: number;
    average_stars?: number | null;
    average_destruction_pct?: number | null;
    evidence_summary: string;
    improvement_actions: string[];
  };
  coordinator_summary: {
    executive_brief: string;
    immediate_next_actions: string[];
    confidence_note: string;
    provenance_items: ProvenanceItem[];
  };
  created_at: string;
}

export interface AttackPlan {
  id: number;
  war_id: number;
  opponent_id: number;
  player_id?: number | null;
  strategy_name: string;
  town_hall_level: number;
  available_troops_json: string[];
  available_spells_json: string[];
  hero_availability_json: string[];
  scouting_summary: string;
  phases_json: Array<{
    phase_number: number;
    phase_name: string;
    objective: string;
    troops_and_spells: string[];
    timing_seconds: string;
  }>;
  suitability_explanation: string;
  uncertainties_risks_json: string[];
  data_provenance_json: Record<string, string>;
  created_at: string;
}

export interface AttackOutcome {
  id: number;
  war_id: number;
  opponent_id: number;
  player_id: number;
  attack_plan_id?: number | null;
  assignment_id?: number | null;
  planned_strategy: string;
  actual_strategy: string;
  stars_achieved: number;
  destruction_percentage: number;
  outcome_status: string;
  execution_notes?: string | null;
  plan_vs_actual_diff: string;
  recorded_at: string;
}

export interface PerformanceAnalytics {
  total_outcomes: number;
  avg_stars?: number | null;
  avg_destruction_pct?: number | null;
  three_star_count: number;
  two_star_count: number;
  one_star_count: number;
  zero_star_count: number;
  plan_adherence_rate?: number | null;
  strategy_breakdown: Array<{
    strategy_name: string;
    attempts: number;
    avg_stars: number;
    avg_destruction_pct: number;
    three_star_rate: number;
  }>;
  data_note: string;
}

export interface SystemStatus {
  app_name: string;
  environment: string;
  ai_provider: string;
  ai_model: string;
  ai_configured: boolean;
  ai_timeout_seconds: number;
  ai_max_retries: number;
  database_backend: string;
}
