 'use client';

import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import type { Claim, Score } from './types';

export const API = process.env.NEXT_PUBLIC_LEDGER_API || 'http://127.0.0.1:8000';
export const category = ['Unassigned', 'Strategy', 'Partnership', 'Product or deployment', 'Investment commitment', 'Measured outcome'];
export const human = (value: string) => value.replaceAll('_', ' ').replace(/^./, s => s.toUpperCase());
export const pct = (value?: number | null) => value == null ? '—' : (value * 100).toFixed(2) + '%';
export const decimal = (value: number | null | undefined, digits = 1) => value == null ? '—' : value.toFixed(digits);
export const localDate = (value: string) => new Intl.DateTimeFormat('en-IN', {day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC'}).format(new Date(value + 'T00:00:00Z'));

export async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(API + url, options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({})) as { detail?: unknown };
    throw new Error(typeof payload.detail === 'string' ? payload.detail : 'Request failed (' + response.status + ').');
  }
  return response.json() as Promise<T>;
}

export function useData<T>(path: string | null) {
  const [result, setResult] = useState<{ path: string; data?: T; error?: string } | null>(null);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    void request<T>(path, { signal: controller.signal }).then(data => setResult({ path, data }))
      .catch((err: Error) => { if (!controller.signal.aborted) setResult({ path, error: err.message }); });
    return () => controller.abort();
  }, [path]);
  if (!path || result?.path !== path) return { data: undefined, error: undefined, loading: !!path };
  return { ...result, loading: false };
}

export function Panel({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return <section className="panel"><div className="panel-title"><h2>{title}</h2>{note && <p>{note}</p>}</div>{children}</section>;
}
export function Notice({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return <div className={'notice' + (error ? ' error' : '')} role={error ? 'alert' : 'status'}>{children}</div>;
}
export function Tag({ children, kind = '' }: { children: ReactNode; kind?: string }) {
  return <span className={'tag ' + kind}>{children}</span>;
}
export function Explain({ title = 'How this result is produced', children }: { title?: string; children: ReactNode }) {
  return <details className="explain"><summary>{title}</summary><div>{children}</div></details>;
}
export function ClaimBlock({ claim, score }: { claim: Claim; score?: Score }) {
  return <article className="claim">
    <div className="cluster"><Tag>{human(claim.type)}</Tag><Tag>{human(claim.modality)}</Tag>{score && <Tag kind="positive">DQI {score.dqi}</Tag>}</div>
    <blockquote>{claim.quote}</blockquote>
    <div className="muted">Excerpt characters {claim.start}–{claim.end}{claim.page && ' · PDF page ' + claim.page}{claim.metric && ' · ' + human(claim.metric)}</div>
    {claim.quantities.length > 0 && <dl className="quantity-list">{claim.quantities.map((item, i) =>
      <div key={i}><dt>{item.literal}</dt><dd>{human(item.comparator)} {item.currency ?? ''} {item.normalized.toLocaleString('en-IN')}</dd></div>)}</dl>}
    <Explain title="Why this text was extracted as a claim"><p>This rule-based extractor found AI-related language and classified the quoted text as <strong>{human(claim.type)}</strong> with <strong>{human(claim.modality)}</strong> modality. {claim.metric ? `It also detected the ${human(claim.metric)} metric.` : 'No specific financial or operating metric was detected.'}</p></Explain>
    {score && <details><summary>Why these scores?</summary><dl className="checks">{Object.entries(score.dimensions).map(([label, value]) =>
      <div key={label}><dt>{human(label)} · {value}/4</dt><dd>{score.explanations[label]}</dd></div>)}</dl></details>}
  </article>;
}
