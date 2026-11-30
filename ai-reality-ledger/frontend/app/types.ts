export type Event = {
  id: string; ticker: string; company: string; sector: string; date: string; title: string;
  initiative: string; source_org: string; source_type: string; url: string; filing?: string;
  category: number; dqi: number; pii: number; dimensions: Record<string, number>;
};
export type Claim = {
  id: string; document_id: string; company: string; ticker: string; initiative: string; date: string;
  quote: string; start: number; end: number; page: number | null; type: string; modality: string; metric: string | null;
  quantities: { literal: string; amount: number; normalized: number; unit: string | null; currency: string | null; comparator: string }[];
};
export type Score = { id: string; dqi: number; pii: number; dimensions: Record<string, number>; explanations: Record<string, string>; missing: string[] };
export type Life = { claim_id: string; state: string; history: { date: string; state: string; source_id: string; reason: string }[] };
export type Evidence = {
  id: string; document_id: string; date: string; title: string; url: string; quote: string; rank_score: number; source_org: string; page: number | null;
  checks: Record<string, unknown> & { decision: string; reason: string };
};
export type StudyValue = { n: number; mean: number | null; median: number | null; wins: number; reference_interval: [number, number] | null };
export type Return = { day: number; date: string; ar: number | null; car: number | null; stock_return: number | null; benchmark_return: number | null; expected: number | null; relative_volume: number | null };
export type Market = {
  id: string; ticker: string; company: string; event_date: string; publication_date: string; alpha: number;
  beta: number; estimation_n: number; timing: string; alternate_date: string | null; alternate_primary: number | null;
  volume_ratio_day_zero: number | null; windows: Record<string, number | null>; path: Return[];
  overlap: boolean; same_day_count: number; clean_event: boolean; corporate_flags: { date: string; types: string[] }[];
};
export type Benchmark = {
  status: string; limitations: string; independent_annotations: number;
  results: { model: string; n: number; recall_at_1: number; recall_at_3: number; mrr_at_8: number }[];
  cases: { model: string; event: string; positive: string; cutoff: string; rank: number | null; reason: string; results: string[] }[];
  skipped: Record<string, string>;
};
export type Finance = {
  benchmark: string; market_model: string; return_convention: string; estimand: string; estimation: number[];
  eligible_n: number; firms: number; dates: number; clean_n: number; inference: string;
  windows: Record<string, StudyValue>; path: (StudyValue & { day: number })[];
  regression: { status: string; reason: string };
  groups: Record<string, (StudyValue & { group: string })[]>;
  sensitivity: Record<string, StudyValue | (StudyValue & { ticker: string })[]>;
};
export type Summary = {
  snapshot: string; as_of: string; companies: number; documents: number; announcements: number; claims: number;
  candidate_evidence: number; documented_progress: number; states: Record<string, number>;
  independent_annotations: number; finance: Finance; benchmark: Benchmark;
};
export type Detail = { event: Event; claims: Claim[]; scores: Score[]; lifecycles: Life[]; market: Market | null };
export type ResponseEvidence = { evidence: Evidence[]; lifecycle: Life | null; as_of: string };
export type GraphData = { nodes: { id: string; label: string; kind: string }[]; edges: { id: string; source: string; target: string; relation: string }[] };
