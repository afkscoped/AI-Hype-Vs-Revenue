'use client';

import { useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { Analyzer, Review } from './forms';
import { MarketCurve, MarketEvent, Statistics } from './market';
import { Chart, Network } from './visuals';
import { API, category, ClaimBlock, decimal, Explain, human, localDate, Notice, Panel, pct, Tag, useData } from './shared';
import type { Claim, CredibilitySnap, Detail, Event, GraphData, ResponseEvidence, Summary } from './types';

const views = {
  overview: 'Research overview',
  announcements: 'Announcement explorer',
  analyzer: 'Document analyzer',
  disclosure: 'Disclosure quality lab',
  lifecycle: 'Commitment lifecycle',
  verification: 'Evidence verification',
  graph: 'Corporate knowledge graph',
  market: 'Event study lab',
  observatory: 'Hype vs reality',
  benchmark: 'NLP benchmarks',
  econometrics: 'Econometrics & statistics',
  annotation: 'Annotation studio',
  publication: 'Research & publication',
};
type View = keyof typeof views;
const groups: { label: string; links: View[] }[] = [
  { label: 'Workspace', links: ['overview', 'announcements', 'analyzer', 'disclosure'] },
  { label: 'Evidence', links: ['lifecycle', 'verification', 'graph'] },
  { label: 'Experiments', links: ['market', 'observatory', 'benchmark', 'econometrics'] },
  { label: 'Research', links: ['annotation', 'publication'] },
];
const symbols = ['◫', '▤', '◩', '⌗', '◴', '◉', '◇', '⌁', '◍', '◈', '▥', '⊞', '□'];
const dimensions = ['financial_specificity', 'implementation_maturity', 'commercial_evidence',
  'commitment_clarity', 'verifiability', 'promotional_intensity'];
const guidance: Partial<Record<View, string>> = {
  overview: 'Tracking the distance between corporate AI promises and documented commercial reality. Follow the guided Wipro path: source announcement, claim score, dated evidence, and market reaction.',
  announcements: 'Filter by company, sector, category, year, DQI, or PII. Select any row to inspect extracted claims, relevance class, and event-study CAR.',
  analyzer: 'Upload a PDF, HTML, CSV, JSON, DOCX, or paste an official filing. Extracts atomic claims, 5-class relevance, and rubric scores with exact character highlights.',
  disclosure: 'Inspect 0–4 disclosure rubric dimensions alongside alternative DQI formulations (financial/commercial, maturity-only, and verifiability-weighted).',
  lifecycle: 'Query what was publicly observable as of any chosen date. Ex ante uses strictly prior sources; ex post includes follow-up evidence and fulfilment ratios.',
  verification: 'Interactive verification laboratory: switch retrieval rankers (Hybrid, RRF, BM25, TF–IDF, Dense LSA) and toggle temporal, entity, metric, or numerical guards live.',
  graph: 'Temporal corporate knowledge graph connecting issuers, initiatives, partners, claims, metrics, periods, and market events.',
  market: 'Event-study workbench with NIFTY 50 OLS market model, daily abnormal returns, multi-window CAR switching, volume ratios, and CSV export.',
  observatory: 'Combines DQI/PII, elapsed follow-up cohorts, Corporate AI Reality Gap status, and point-in-time Bayesian-shrunk company credibility.',
  benchmark: 'Compares retrieval rankers, component ablation sweeps, leakage-resistant GroupKFold/chronological supervised baselines, and isolated synthetic challenge cases.',
  econometrics: 'Multi-window tests (t, BMP, Kolari–Pynnönen, Corrado rank, Holm, sign, Wilcoxon), Welch/Mann–Whitney subgroup comparisons, and nested HC3 OLS regressions.',
  annotation: 'Human annotation studio storing local review submissions separately from frozen machine labels.',
  publication: 'Download protocol, codebook, manuscript, figures (SVG/PNG/PDF), and derived datasets.',
};

function Stat({ label, value }: { label: string; value: string | number }) {
  return <div><span>{label}</span><strong>{value}</strong></div>;
}

function AnnouncementTable({ rows, open }: { rows: Event[]; open: (id: string) => void }) {
  if (!rows.length) return <Notice>No announcement matches the selected filters.</Notice>;
  return <div className="scroll"><table><thead><tr><th>Announcement</th><th>Published</th><th>Category</th><th>DQI</th><th>PII</th></tr></thead>
    <tbody>{rows.map(e => <tr key={e.id}><td><button className="text-button" onClick={() => open(e.id)}>{e.title}</button><br/><span className="muted">{e.ticker} · {e.sector}</span></td>
      <td>{localDate(e.date)}</td><td>{category[e.category]}</td><td><span className="score">{e.dqi}</span></td><td>{e.pii}</td></tr>)}</tbody>
  </table></div>;
}

function Overview({ summary, events, open }: { summary: Summary; events: Event[]; open: (id: string) => void }) {
  const main = summary.finance.windows.primary;
  const years = [...new Set(events.map(event => event.date.slice(0, 4)))].sort();
  const sectors = [...new Set(events.map(event => event.sector))].sort();
  return <>
    <div className="hero">
      <div className="hero-copy"><div className="overline">INDIAN EQUITIES RESEARCH</div>
        <h1>From AI promises<br/>to public evidence</h1>
        <p>Tracking the distance between corporate AI promises and documented commercial reality across Indian listed equities.</p>
        <a className="hero-button" href="#announcements/wipro-ai360">Start the guided Wipro demo</a>
      </div>
      <div className="hero-data"><span>PRIMARY MARKET WINDOW</span><strong>{pct(main.mean)}</strong>
        <p>Mean cumulative abnormal return<br/>[-1, +1] trading days · {main.n} eligible events</p>
        <div className="hero-rule"/><small>Exploratory convenience pilot · {summary.snapshot}</small></div>
    </div>
    <div className="stats">
      <Stat label="Listed issuers" value={summary.companies}/><Stat label="Official disclosures" value={summary.documents}/>
      <Stat label="Extracted claims" value={summary.claims}/><Stat label="Claims with follow-up progress" value={summary.documented_progress}/>
    </div>
    <section className="demo-route" aria-label="Suggested demonstration flow"><div><span className="overline">SUGGESTED DEMO FLOW</span><strong>One source, one claim, one evidence trail, one market result.</strong></div><div className="demo-links"><a href="#announcements/wipro-ai360">1. Source</a><a href="#disclosure/wipro-ai360">2. Score</a><a href="#verification/wipro-ai360">3. Evidence</a><a href="#market/wipro-ai360">4. Market</a></div></section>
    <div className="split">
      <Panel title="Market reaction" note={'Balanced event cohort · ' + summary.finance.benchmark}>
        <MarketCurve finance={summary.finance} />
      </Panel>
      <Panel title="Disclosure coverage" note="Announcements by publication year">
        <Chart label="Count of announcements by year" option={{
          tooltip: { trigger: 'axis' }, grid: { left: 35, right: 18, top: 24, bottom: 35 },
          xAxis: { type: 'category', data: years }, yAxis: { type: 'value', minInterval: 1 },
          series: [{ type: 'bar', barMaxWidth: 34, data: years.map(y => events.filter(e => e.date.startsWith(y)).length) }],
        }} />
      </Panel>
    </div>
    <Panel title="Sector & taxonomy breakdown" note="Distribution of archived announcements">
      <Chart label="Announcements by sector" height={210} option={{
        tooltip: { trigger: 'axis' }, grid: { left: 165, right: 20, top: 14, bottom: 26 },
        xAxis: { type: 'value', minInterval: 1 }, yAxis: { type: 'category', data: sectors },
        series: [{ type: 'bar', barMaxWidth: 26, data: sectors.map(s => events.filter(e => e.sector === s).length) }],
      }} />
    </Panel>
    <Panel title="Recent pilot disclosures"><AnnouncementTable rows={events.slice(0, 8)} open={open}/></Panel>
  </>;
}

function Filters({ events, open, detail }: { events: Event[]; open: (id: string) => void; detail: Detail | undefined }) {
  const [query, setQuery] = useState('');
  const [ticker, setTicker] = useState('');
  const [sector, setSector] = useState('');
  const [kind, setKind] = useState('');
  const [year, setYear] = useState('');
  const [minimum, setMinimum] = useState(0);
  const [minPii, setMinPii] = useState(0);
  const tickers = [...new Set(events.map(e => e.ticker))].sort();
  const sectors = [...new Set(events.map(e => e.sector))].sort();
  const years = [...new Set(events.map(e => e.date.slice(0,4)))].sort();
  const rows = events.filter(event => (!ticker || event.ticker === ticker) && (!sector || event.sector === sector) &&
    (!kind || event.category === +kind) && (!year || event.date.startsWith(year)) && event.dqi >= minimum && event.pii >= minPii &&
    [event.title, event.company, event.ticker].join(' ').toLowerCase().includes(query.toLowerCase()));
  return <>
    <Panel title="Disclosures" note={rows.length + ' of ' + events.length + ' announcements'}>
      <div className="filters">
        <label>Search<input value={query} onChange={e => setQuery(e.target.value)} placeholder="Issuer or announcement"/></label>
        <label>Company<select value={ticker} onChange={e => setTicker(e.target.value)}><option value="">All companies</option>{tickers.map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Sector<select value={sector} onChange={e => setSector(e.target.value)}><option value="">All sectors</option>{sectors.map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Category<select value={kind} onChange={e => setKind(e.target.value)}><option value="">All categories</option>{category.slice(1).map((v,i) => <option key={v} value={i+1}>{v}</option>)}</select></label>
        <label>Year<select value={year} onChange={e => setYear(e.target.value)}><option value="">All years</option>{years.map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Min DQI<input type="number" value={minimum} min={0} max={100} onChange={e => setMinimum(+e.target.value)}/></label>
        <label>Min PII<input type="number" value={minPii} min={0} max={100} onChange={e => setMinPii(+e.target.value)}/></label>
        <button className="quiet-button" type="button" onClick={() => { setQuery(''); setTicker(''); setSector(''); setKind(''); setYear(''); setMinimum(0); setMinPii(0); }}>Reset filters</button>
      </div>
      <AnnouncementTable rows={rows} open={open}/>
    </Panel>
    {detail && <DetailPanel detail={detail}/>}
  </>;
}

function DetailPanel({ detail }: { detail: Detail }) {
  const e = detail.event;
  return <Panel title={e.title} note={e.company + ' · ' + localDate(e.date)}>
    <div className="cluster"><Tag kind="positive">DQI {e.dqi}</Tag><Tag>PII {e.pii}</Tag><Tag>{category[e.category]}</Tag>{e.relevance_class && <Tag>{human(e.relevance_class)}</Tag>}<Tag>CAR [-1,+1] {pct(detail.market?.windows.primary)}</Tag></div>
    <div className="cluster"><a href={e.url} target="_blank" rel="noreferrer">Read source from {e.source_org}</a>{e.filing && <a href={e.filing} target="_blank" rel="noreferrer">Exchange filing</a>}</div>
    {detail.claims.map(claim => <ClaimBlock key={claim.id} claim={claim} score={detail.scores.find(s => s.id === claim.id)}/>)}
  </Panel>;
}

function Disclosure({ events, detail }: { events: Event[]; detail?: Detail }) {
  const [weight, setWeight] = useState(1);
  const selected = detail?.event;
  const firstScore = detail?.scores[0];
  return <>
    <div className="dual top">
      <Panel title="Disclosure profile" note={selected?.title}>
        {selected ? <><Chart label="Six disclosure dimensions on a zero to four scale" height={320} option={{
          radar: { radius: '60%', indicator: dimensions.map(name => ({ name: human(name), max: 4 })) },
          series: [{ type: 'radar', data: [{ value: dimensions.map(name => selected.dimensions[name]), areaStyle: { opacity: .16 } }] }],
        }}/>
        <label>Exploratory financial specificity weight · {weight}<input type="range" min={0} max={5} step={.5} value={weight} onChange={e => setWeight(+e.target.value)}/></label>
        <p className="muted">Exploratory weighted DQI {decimal(25 * dimensions.slice(0,5).reduce((sum,key,i) => sum + selected.dimensions[key] * (i === 0 ? weight : 1), 0) / (4+weight))} · frozen DQI {selected.dqi}</p>
        {firstScore?.alternative_indices && <div className="cluster">
          <Tag>Fin+Comm DQI {firstScore.alternative_indices.financial_commercial}</Tag>
          <Tag>Maturity-only {firstScore.alternative_indices.maturity_only}</Tag>
          <Tag>Verif-weighted {firstScore.alternative_indices.verifiability_weighted}</Tag>
        </div>}</> : <Notice>Choose an announcement.</Notice>}
      </Panel>
      <Panel title="Quality and promotion" note="Rule-based scores for archived excerpts.">
        <Chart label="Announcement disclosure quality and promotional intensity scatter plot" height={340} option={{
          tooltip: { trigger: 'item', formatter: param => { const row = Array.isArray(param) ? param[0] : param; const value = row.value as [number, number, string]; return value?.[2] ?? ''; } },
          xAxis: { name: 'Disclosure quality', nameLocation: 'middle', nameGap: 25, type: 'value', max: 100 },
          yAxis: { name: 'Promotion', type: 'value', max: 100 }, grid: { left: 60, right: 32, bottom: 55 },
          series: [{ type: 'scatter', symbolSize: 9, data: events.map(e => [e.dqi, e.pii, e.ticker + ' · ' + e.date]) }],
        }}/>
      </Panel>
    </div>
    {detail && <DetailPanel detail={detail}/>}
  </>;
}

function EvidenceView({ detail, cutoff, verification }: { detail: Detail; cutoff: string; verification: boolean }) {
  const [claimId, setClaimId] = useState(detail.claims.find(c => c.type === 'investment')?.id ?? detail.claims[0]?.id ?? '');
  const [mode, setMode] = useState<'ex_ante' | 'ex_post'>('ex_post');
  const [asof, setAsOf] = useState(cutoff);
  const [ranker, setRanker] = useState<'hybrid' | 'rrf' | 'bm25' | 'tfidf' | 'dense'>('hybrid');
  const [useTemporal, setUseTemporal] = useState(true);
  const [useEntity, setUseEntity] = useState(true);
  const [useNum, setUseNum] = useState(true);
  const [useMetric, setUseMetric] = useState(true);
  const [useDense, setUseDense] = useState(true);
  const [useRerank, setUseRerank] = useState(true);

  const selected = detail.claims.find(c => c.id === claimId);
  const qs = new URLSearchParams({
    as_of: asof, mode, ranker,
    use_temporal_filter: String(useTemporal),
    use_entity_match: String(useEntity),
    use_numerical_check: String(useNum),
    use_metric_check: String(useMetric),
    use_dense: String(useDense),
    use_reranker: String(useRerank),
  });
  const data = useData<ResponseEvidence>(claimId && asof ? '/api/claims/' + claimId + '/evidence?' + qs.toString() : null);

  return <div className="dual top"><Panel title={verification ? 'Verification & ablation controls' : 'Commitment and observation date'}>
    <div className="form">
      <label>Claim<select value={claimId} onChange={e => setClaimId(e.target.value)}>{detail.claims.map(c => <option key={c.id} value={c.id}>{c.quote.slice(0, 85)}</option>)}</select></label>
      <div className="dual">
        <label>Evidence mode<select value={mode} onChange={e => { const next = e.target.value as typeof mode; setMode(next); setAsOf(next === 'ex_ante' ? detail.event.date : cutoff); }}>
          <option value="ex_post">Ex post · later sources</option><option value="ex_ante">Ex ante · prior sources</option></select></label>
        <label>As of<input value={asof} type="date" max={cutoff} min={mode === 'ex_post' ? detail.event.date : undefined} onChange={e => setAsOf(e.target.value)}/></label>
      </div>
      {verification && <>
        <label>Retrieval ranker<select value={ranker} onChange={e => setRanker(e.target.value as typeof ranker)}>
          <option value="hybrid">Temporal hybrid + rerank</option>
          <option value="rrf">Reciprocal Rank Fusion (RRF)</option>
          <option value="bm25">BM25 lexical</option>
          <option value="tfidf">Character n-gram TF–IDF</option>
          <option value="dense">Dense LSA semantic (RAG)</option>
        </select></label>
        <div className="cluster">
          <label className="check-pill"><input type="checkbox" checked={useTemporal} onChange={e => setUseTemporal(e.target.checked)}/> Temporal gate</label>
          <label className="check-pill"><input type="checkbox" checked={useEntity} onChange={e => setUseEntity(e.target.checked)}/> Entity match</label>
          <label className="check-pill"><input type="checkbox" checked={useMetric} onChange={e => setUseMetric(e.target.checked)}/> Metric check</label>
          <label className="check-pill"><input type="checkbox" checked={useNum} onChange={e => setUseNum(e.target.checked)}/> Numeric check</label>
          <label className="check-pill"><input type="checkbox" checked={useDense} onChange={e => setUseDense(e.target.checked)}/> Dense LSA</label>
          <label className="check-pill"><input type="checkbox" checked={useRerank} onChange={e => setUseRerank(e.target.checked)}/> Reranker</label>
        </div>
      </>}
    </div>
    {selected && <ClaimBlock claim={selected} score={detail.scores.find(s => s.id === selected.id)}/>}
    {data.data?.lifecycle && <div className="timeline">
      <div className="cluster">
        <Tag kind="positive">{human(data.data.lifecycle.state)}</Tag>
        {data.data.lifecycle.lifecycle_stage && <Tag>{human(data.data.lifecycle.lifecycle_stage)}</Tag>}
      </div>
      {data.data.lifecycle.fulfilment_ratio != null && <p className="muted">Documented fulfilment ratio: {String(data.data.lifecycle.fulfilment_ratio)}</p>}
      {data.data.lifecycle.history.map(item => <article key={item.date + item.source_id + item.state}><time>{item.date}</time><strong>{human(item.state)}</strong><p>{item.reason}</p></article>)}
    </div>}
  </Panel>
  <Panel title="Retrieved disclosures" note="Ranked and verified dynamically under the active component toggles.">
    {data.loading && <Notice>Searching the dated corpus…</Notice>}
    {data.error && <Notice error>{data.error}</Notice>}
    {data.data && !data.data.evidence.length && <Notice>No candidate passes the active filters in the archived corpus.</Notice>}
    {data.data?.evidence.map(row => <article className="claim" key={row.id}>
      <div className="cluster"><Tag kind={row.checks.decision === 'documented_progress' ? 'positive' : ''}>{human(row.checks.decision)}</Tag>{row.checks.stance && <Tag>{human(String(row.checks.stance))}</Tag>}<time>{row.date}</time></div>
      <h3>{row.title}</h3><blockquote>{row.quote}</blockquote><p>{row.checks.reason}</p>
      <a href={row.url} target="_blank" rel="noreferrer">Read source from {row.source_org}</a>
      {row.rank_explanation && <Explain title="Retrieval & reranking components"><dl className="checks">{Object.entries(row.rank_explanation).map(([key, value]) => <div key={key}><dt>{human(key)}</dt><dd>{String(value).replaceAll('_', ' ')}</dd></div>)}</dl></Explain>}
      <details><summary>Consistency checks</summary><dl className="checks">{Object.entries(row.checks).filter(([,val]) => typeof val === 'string').map(([key,val]) =>
        <div key={key}><dt>{human(key)}</dt><dd>{human(String(val))}</dd></div>)}</dl></details>
    </article>)}
  </Panel></div>;
}

type Observation = {
  id: string; ticker: string; title: string; claim_count: number; evidence_coverage_count: number; progress_count: number;
  dqi: number; pii: number; elapsed_follow_up_months: number[]; primary_car: number | null; drift_car: number | null;
  gap_status?: string; exploratory_gap_index?: number | null;
};

function Observations({ summary }: { summary: Summary }) {
  const api = useData<Observation[]>('/api/observatory');
  const creds: CredibilitySnap[] = summary.credibility?.snapshots ?? [];
  return <><div className="stats small"><Stat label="Claims with a progress signal" value={summary.documented_progress}/><Stat label="Retrieved passages" value={summary.candidate_evidence}/>
    <Stat label="Independent annotations" value={summary.independent_annotations}/></div>
    <Notice>Follow-up status depends on archived source coverage. Insufficient evidence remains unverified rather than implying deception.</Notice>
    <Panel title="Announcement-day scores, Corporate AI Reality Gap, and subsequent returns">
      {api.loading && <Notice>Loading follow-up coverage…</Notice>}
      {api.error && <Notice error>{api.error}</Notice>}
      {api.data && <div className="scroll"><table><thead><tr><th>Announcement</th><th>Coverage</th><th>Progress</th><th>Elapsed cohorts</th><th>DQI</th><th>PII</th><th>Reality Gap</th><th>CAR [-1,+1]</th><th>CAR [+2,+20]</th></tr></thead>
        <tbody>{api.data.map(e => <tr key={e.id}><td>{e.title}</td>
          <td>{e.evidence_coverage_count} / {e.claim_count}</td><td>{e.progress_count}</td>
          <td>{e.elapsed_follow_up_months.map(month => month + 'm').join(', ') || '—'}</td>
          <td>{e.dqi}</td><td>{e.pii}</td><td>{e.exploratory_gap_index != null ? decimal(e.exploratory_gap_index, 3) : 'Unverified'}</td>
          <td>{pct(e.primary_car)}</td><td>{pct(e.drift_car)}</td></tr>)}</tbody></table></div>}
    </Panel>
    {creds.length > 0 && <Panel title="Historical corporate credibility (point-in-time Bayesian shrinkage)" note={summary.credibility?.note}>
      <div className="scroll"><table><thead><tr><th>Ticker</th><th>Assessable claims</th><th>Progress</th><th>Contradictions</th><th>Revisions</th><th>Shrunk credibility</th><th>Status</th></tr></thead>
        <tbody>{creds.map(c => <tr key={c.ticker}><td>{c.ticker}</td><td>{c.assessable_claims}</td><td>{c.progress_count}</td><td>{c.contradiction_count}</td><td>{c.revision_count}</td><td>{c.shrunk_credibility_score != null ? decimal(c.shrunk_credibility_score, 3) : '—'}</td><td>{human(c.status)}</td></tr>)}</tbody></table></div>
    </Panel>}
  </>;
}

function Benchmarks({ summary }: { summary: Summary }) {
  const bench = summary.benchmark;
  return <><Notice>{bench.limitations}</Notice>
    <Panel title="Retrieval comparison">
      <div className="scroll"><table><thead><tr><th>Method</th><th>Cases</th><th>Recall@1</th><th>Recall@3</th><th>MRR@8</th></tr></thead><tbody>
        {bench.results.map(row => <tr key={row.model}><td>{row.model}</td><td>{row.n}</td><td>{pct(row.recall_at_1)}</td><td>{pct(row.recall_at_3)}</td><td>{decimal(row.mrr_at_8,3)}</td></tr>)}
      </tbody></table></div>
    </Panel>
    {bench.ablations && <Panel title="Component ablation study" note="Isolating temporal filtering, entity match, metric/numeric checks, lexical/dense channels, reranker, and abstention.">
      <div className="scroll"><table><thead><tr><th>Variant</th><th>Cases</th><th>Recall@1</th><th>Recall@3</th><th>MRR@8</th><th>Latency (ms)</th></tr></thead><tbody>
        {bench.ablations.map(row => <tr key={row.variant}><td>{row.variant}</td><td>{row.n}</td><td>{pct(row.recall_at_1)}</td><td>{pct(row.recall_at_3)}</td><td>{decimal(row.mrr_at_8,3)}</td><td>{decimal(row.latency_ms, 1)}</td></tr>)}
      </tbody></table></div>
    </Panel>}
    {bench.supervised_baseline && <Panel title="Supervised TF–IDF + Logistic Regression baseline (leakage-resistant splits)" note={bench.supervised_baseline.note}>
      <div className="stats small">
        <div><span>Issuer-grouped CV accuracy</span><strong>{pct(bench.supervised_baseline.issuer_grouped_cv?.accuracy)}</strong></div>
        <div><span>Issuer-grouped Macro F1</span><strong>{decimal(bench.supervised_baseline.issuer_grouped_cv?.macro_f1, 3)}</strong></div>
        <div><span>Chronological test accuracy</span><strong>{pct(bench.supervised_baseline.chronological_split?.accuracy)}</strong></div>
        <div><span>Chronological Macro F1</span><strong>{decimal(bench.supervised_baseline.chronological_split?.macro_f1, 3)}</strong></div>
      </div>
    </Panel>}
    {bench.challenge_cases && <Panel title="Isolated synthetic challenge cases" note={`Pass rate: ${pct(bench.challenge_pass_rate)} · Strictly separated from empirical data.`}>
      <div className="scroll"><table><thead><tr><th>ID</th><th>Challenge category</th><th>Decision</th><th>Stance</th><th>Numerical check</th><th>Passed</th></tr></thead><tbody>
        {bench.challenge_cases.map(row => <tr key={row.id}><td>{row.id}</td><td>{row.category}</td><td>{human(row.decision)}</td><td>{human(row.stance)}</td><td>{human(row.numerical)}</td><td><Tag kind={row.passed ? 'positive' : 'caution'}>{row.passed ? 'Pass' : 'Fail'}</Tag></td></tr>)}
      </tbody></table></div>
    </Panel>}
    <Panel title="Case-level probe audit"><div className="scroll"><table><thead><tr><th>Model</th><th>Query disclosure</th><th>Known relevant source</th><th>Rank</th></tr></thead><tbody>
      {bench.cases.map(row => <tr key={row.model + row.event}><td>{row.model}</td><td>{row.event}</td><td>{row.positive}</td><td>{row.rank ?? 'Miss'}</td></tr>)}
    </tbody></table></div></Panel>
  </>;
}

function GraphView({ events, cutoff }: { events: Event[]; cutoff: string }) {
  const [ticker, setTicker] = useState('WIPRO');
  const [asof, setAsOf] = useState(cutoff);
  const [search, setSearch] = useState('');
  const graph = useData<GraphData>('/api/graph?' + new URLSearchParams({ticker, ...(asof ? {as_of:asof} : {})}));
  const filtered = useMemo(() => {
    if (!graph.data) return undefined;
    if (!search.trim()) return graph.data;
    const q = search.toLowerCase();
    const keep = new Set(graph.data.nodes.filter(n => n.label.toLowerCase().includes(q) || n.kind.toLowerCase().includes(q)).map(n => n.id));
    const edges = graph.data.edges.filter(e => keep.has(e.source) || keep.has(e.target));
    edges.forEach(e => { keep.add(e.source); keep.add(e.target); });
    return { nodes: graph.data.nodes.filter(n => keep.has(n.id)), edges };
  }, [graph.data, search]);

  return <Panel title="Issuer, claim, metric & market network"><div className="filters">
    <label>Company<select value={ticker} onChange={e => setTicker(e.target.value)}><option value="">All companies</option>
      {[...new Set(events.map(e => e.ticker))].sort().map(v => <option key={v}>{v}</option>)}</select></label>
    <label>As of<input type="date" value={asof} max={cutoff} onChange={e => setAsOf(e.target.value)}/></label>
    <label>Filter nodes<input value={search} onChange={e => setSearch(e.target.value)} placeholder="Initiative, metric, or claim"/></label>
  </div>
    <div className="cluster"><Tag kind="positive">Company</Tag><Tag kind="caution">Initiative</Tag><Tag>Partner / Claim / Metric / Market</Tag></div>
    {graph.error ? <Notice error>{graph.error}</Notice> : graph.loading ? <Notice>Loading graph…</Notice> :
      filtered?.nodes.length ? <Network graph={filtered}/> : <Notice>No nodes match the selected date and filter.</Notice>}
  </Panel>;
}

function Publication() {
  const exports = useData<string[]>('/api/exports');
  const docs = useData<string[]>('/api/research');
  return <><Panel title="Keeping the dataset current" note="Frozen snapshots remain reproducible while the private source cache can be refreshed."><p>Run <code>python scripts/acquire_market.py --refresh</code> to download current market prices and corporate actions. Then run <code>python scripts/run_research_pipeline.py --snapshot pilot-refresh-YYYYMMDD</code>.</p></Panel><div className="dual top">
    <Panel title="Research documents">{docs.error && <Notice error>{docs.error}</Notice>}
      <ul className="download-list">{docs.data?.map(file => <li key={file}><a href={API + '/api/research/' + file}>{human(file)}</a></li>)}</ul>
    </Panel>
    <Panel title="Frozen snapshot exports" note="Derived tables, SQLite artifacts, and SVG/PNG/PDF figures.">
      {exports.error && <Notice error>{exports.error}</Notice>}
      <ul className="download-list">{exports.data?.map(file => <li key={file}><a href={API + '/api/exports/' + file}>{file}</a></li>)}</ul>
    </Panel>
  </div></>;
}

export default function Ledger() {
  const [view, setView] = useState<View>('overview');
  const [eventId, setEventId] = useState('');
  const [dark, setDark] = useState(false);
  const overview = useData<Summary>('/api/overview');
  const announcements = useData<Event[]>('/api/announcements');
  const events = useMemo(() => announcements.data ?? [], [announcements.data]);
  const selected = eventId || events.find(event => event.id === 'wipro-ai360')?.id || events[0]?.id;
  const detail = useData<Detail>(selected && ['announcements','disclosure','lifecycle','verification','market'].includes(view) ? '/api/announcements/' + selected : null);
  const claims = useData<Claim[]>(view === 'annotation' ? '/api/claims' : null);
  const summary = overview.data;
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }, [dark]);
  useEffect(() => {
    function sync() {
      const address = window.location.hash.slice(1).split('/');
      setView(Object.hasOwn(views,address[0]) ? address[0] as View : 'overview');
      if (address[1]) setEventId(address[1]);
    }
    sync();
    window.addEventListener('hashchange', sync);
    return () => window.removeEventListener('hashchange', sync);
  }, []);
  function open(id: string) {
    setEventId(id);
    window.location.hash = 'announcements/' + id;
  }
  function current(): ReactNode {
    if (overview.error || announcements.error) return <Notice error>{overview.error || announcements.error} Start the local API and refresh this page.</Notice>;
    if (!summary || announcements.loading) return <Notice>Loading the sealed research snapshot…</Notice>;
    switch (view) {
      case 'overview': return <Overview summary={summary} events={events} open={open}/>;
      case 'announcements': return <Filters events={events} open={open} detail={detail.data}/>;
      case 'analyzer': return <Analyzer cutoff={summary.as_of}/>;
      case 'disclosure': return <Disclosure events={events} detail={detail.data}/>;
      case 'lifecycle':
      case 'verification': return detail.data ? <EvidenceView key={view + selected} detail={detail.data} cutoff={summary.as_of} verification={view === 'verification'}/> : <Notice>Choose an announcement to inspect evidence.</Notice>;
      case 'graph': return <GraphView events={events} cutoff={summary.as_of}/>;
      case 'market': return <MarketEvent market={detail.data?.market ?? null}/>;
      case 'observatory': return <Observations summary={summary}/>;
      case 'benchmark': return <Benchmarks summary={summary}/>;
      case 'econometrics': return <Statistics finance={summary.finance}/>;
      case 'annotation': return claims.error ? <Notice error>{claims.error}</Notice> : claims.data ? <Review claims={claims.data}/> : <Notice>Loading review queue…</Notice>;
      case 'publication': return <Publication/>;
    }
  }
  const selector = ['disclosure','lifecycle','verification','market'].includes(view);
  return <div className="layout">
    <a className="skip" href="#content">Skip to research workspace</a>
    <aside className="sidebar">
      <a className="brand" href="#overview"><span className="brand-icon">▤</span><span>AI Reality Ledger<small>RESEARCH WORKSPACE</small></span></a>
      <nav aria-label="Research workspace">{groups.map(group => <div className="nav-group" key={group.label}>
        <div className="nav-label">{group.label}</div>
        {group.links.map(id => <a aria-current={view === id ? 'page' : undefined} className={view === id ? 'active' : ''} key={id} href={'#'+id}>
          <span aria-hidden="true">{symbols[Object.keys(views).indexOf(id)]}</span>{views[id]}</a>)}</div>)}</nav>
      <div className="sidebar-footer">Indian listed equities<small>Local research edition</small></div>
    </aside>
    <div className="workspace">
      <header className="topbar"><span>{views[view]}</span><div className="cluster">
        {summary && <><Tag kind="positive">{summary.snapshot}</Tag><span className="muted cutoff">As of {localDate(summary.as_of)}</span></>}
        <button type="button" className="quiet-button" onClick={() => setDark(d => !d)}>{dark ? 'Light' : 'Dark'}</button>
        <a href={API + '/docs'} target="_blank" rel="noreferrer">API docs</a>
      </div></header>
      <main id="content" className="content">
        {view !== 'overview' && <div className="page-heading"><h1>{views[view]}</h1>
          {selector && events.length > 0 && <label>Announcement<select value={selected ?? ''} onChange={e => { setEventId(e.target.value); window.location.hash = view + '/' + e.target.value; }}>
            {events.map(e => <option key={e.id} value={e.id}>{e.ticker} · {e.title}</option>)}</select></label>}</div>}
        {guidance[view] && <div className="notice guidance">{guidance[view]}</div>}
        {detail.error && <Notice error>{detail.error}</Notice>}
        {current()}
      </main>
    </div>
  </div>;
}
