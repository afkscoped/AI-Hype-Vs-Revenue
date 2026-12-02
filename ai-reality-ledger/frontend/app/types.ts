export type Event = {
  id: string; ticker: string; company: string; sector: string; date: string; title: string;
  initiative: string; source_org: string; source_type: string; url: string; filing?: string;
  relevance_class?: string; category: number; dqi: number; pii: number; dimensions: Record<string, number>;
};
export type Claim = {
  id: string; document_id: string; company: string; ticker: string; initiative: string; date: string;
  quote: string; start: number; end: number; page: number | null; type: string; modality: string;
  binding_strength?: string; deadline?: string | null; metric: string | null;
  quantities: { literal: string; amount: number; normalized: number; unit: string | null; currency: string | null; comparator: string }[];
};
export type Score = {
  id: string; dqi: number; pii: number;
  alternative_indices?: { financial_commercial: number; maturity_only: number; verifiability_weighted: number };
  dimensions: Record<string, number>; explanations: Record<string, string>; missing: string[];
};
export type Life = {
  claim_id: string; state: string; lifecycle_stage?: string; fulfilment_ratio?: string | number;
  history: { date: string; state: string; stage?: string; source_id: string; reason: string }[];
};
export type Evidence = {
  id: string; document_id: string; date: string; title: string; url: string; quote: string; rank_score: number; source_org: string; page: number | null;
  rank_explanation?: Record<string, string | number | boolean>;
  checks: Record<string, unknown> & { decision: string; stance?: string; reason: string };
};
export type StudyValue = {
  n: number; mean: number | null; median: number | null; wins: number;
  reference_interval: [number, number] | null; bootstrap_mean_interval: [number, number] | null;
  reference_t_p?: number | null; bmp_p?: number | null; kp_adjusted_p?: number | null; holm_adjusted_p?: number | null;
  reference_sign_p: number | null; reference_wilcoxon_p: number | null;
};
export type Return = { day: number; date: string; ar: number | null; car: number | null; stock_return: number | null; benchmark_return: number | null; expected: number | null; relative_volume: number | null };
export type Market = {
  id: string; ticker: string; company: string; event_date: string; publication_date: string; alpha: number;
  beta: number; estimation_n: number; timing: string; alternate_date: string | null; alternate_primary: number | null;
  volume_ratio_day_zero: number | null; std_log_volume_day_zero?: number | null;
  windows: Record<string, number | null>; path: Return[];
  overlap: boolean; same_day_count: number; clean_event: boolean; corporate_flags: { date: string; types: string[] }[];
};
export type RegCoef = { term: string; estimate: number; se_hc3: number; t: number; p: number; ci_low: number; ci_high: number; vif: number | null };
export type RegModel = { model: string; status: string; n: number; r2?: number; adj_r2?: number; f_p?: number | null; coefficients?: RegCoef[] };
export type GroupTest = { comparison: string; n_a: number; n_b: number; mean_a?: number; mean_b?: number; diff?: number; welch_t?: number; welch_p?: number; mann_whitney_p?: number; status: string };
export type Benchmark = {
  status: string; limitations: string; independent_annotations: number;
  results: { model: string; n: number; recall_at_1: number; recall_at_3: number; mrr_at_8: number }[];
  cases: { model: string; event: string; positive: string; cutoff: string; rank: number | null; reason: string; results: string[] }[];
  ablations?: { variant: string; n: number; recall_at_1: number; recall_at_3: number; mrr_at_8: number; latency_ms: number }[];
  challenge_cases?: { id: string; category: string; decision: string; stance: string; numerical: string; passed: boolean; provenance: string }[];
  challenge_pass_rate?: number;
  supervised_baseline?: {
    status: string; note?: string;
    issuer_grouped_cv?: { folds: number; n: number; accuracy: number | null; macro_f1: number | null };
    chronological_split?: { status: string; train_n?: number; test_n?: number; accuracy?: number; macro_f1?: number };
  };
  skipped: Record<string, string>;
};
export type CredibilitySnap = { ticker: string; as_of: string; assessable_claims: number; progress_count: number; contradiction_count: number; revision_count: number; shrunk_credibility_score: number | null; status: string };
export type Finance = {
  benchmark: string; market_model: string; return_convention: string; estimand: string; estimation: number[];
  eligible_n: number; firms: number; dates: number; clean_n: number; inference: string;
  corrado_primary_p?: number | null; group_tests?: GroupTest[];
  windows: Record<string, StudyValue>; path: (StudyValue & { day: number })[]; aar_path: (StudyValue & { day: number; caar_from_daily_means: number | null })[];
  volume: { day_zero_ratio: StudyValue; day_zero_std_log?: StudyValue; event_day_relative_volume: StudyValue };
  dependence: { unique_firms: number; unique_event_dates: number; shared_date_events: number; same_issuer_overlaps: number; clean_events: number };
  regression: { status: string; reason: string; models?: RegModel[] };
  groups: Record<string, (StudyValue & { group: string })[]>;
  sensitivity: Record<string, StudyValue | (StudyValue & { ticker: string })[]>;
};
export type Summary = {
  snapshot: string; as_of: string; companies: number; documents: number; announcements: number; claims: number;
  candidate_evidence: number; documented_progress: number; states: Record<string, number>;
  independent_annotations: number; finance: Finance; benchmark: Benchmark;
  credibility?: { snapshots: CredibilitySnap[]; note: string };
  generated_figures?: string[];
};
export type Detail = { event: Event; claims: Claim[]; scores: Score[]; lifecycles: Life[]; market: Market | null };
export type ResponseEvidence = { evidence: Evidence[]; lifecycle: Life | null; as_of: string; ranker?: string };
export type GraphData = { nodes: { id: string; label: string; kind: string }[]; edges: { id: string; source: string; target: string; relation: string }[] };
