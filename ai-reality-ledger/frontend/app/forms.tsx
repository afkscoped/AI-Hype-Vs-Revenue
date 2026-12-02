'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import type { Claim, Score } from './types';
import { ClaimBlock, human, Notice, Panel, request, Tag, useData } from './shared';

type AnalyzeResponse = {
  claims: Claim[]; scores: Score[]; filename: string; text: string;
  relevance?: { label: string; confidence: number; rationale: string };
};

export function Analyzer({ cutoff }: { cutoff: string }) {
  const [result, setResult] = useState<AnalyzeResponse>();
  const [error, setError] = useState('');
  const [active, setActive] = useState('');
  const characters = useMemo(() => Array.from(result?.text ?? ''), [result]);
  const highlight = result?.claims.find(claim => claim.id === active) ?? result?.claims[0];
  const [pending, setPending] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  // Analyze the prefilled demo disclosure once on load so the page opens with example output.
  useEffect(() => { form.current?.requestSubmit(); }, []);
  async function analyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    if (!(body.get('file') as File)?.size) body.delete('file');
    setPending(true);
    setError('');
    setResult(undefined);
    setActive('');
    try { setResult(await request('/api/analyze', { method: 'POST', body })); }
    catch (err) { setError((err as Error).message); }
    finally { setPending(false); }
  }
  return <div className="dual top">
    <Panel title="Import a disclosure" note="PDF with a text layer, HTML, CSV, JSON, DOCX or UTF-8 text, up to 5 MiB.">
      <form ref={form} onSubmit={analyze} className="form">
        <label>Issuer<input name="issuer" required maxLength={160} defaultValue="Demo issuer (synthetic example)" /></label>
        <div className="dual"><label>NSE ticker<input name="ticker" defaultValue="LOCAL" required /></label>
        <label>Publication date<input name="publication" type="date" defaultValue={cutoff} required /></label></div>
        <label>Initiative<input name="initiative" defaultValue="Demo document-review AI" /></label>
        <label>Document<input name="file" type="file" accept=".pdf,.html,.htm,.txt,.md,.csv,.json,.docx" /></label>
        <label>Or paste a disclosure<textarea rows={7} name="excerpt" defaultValue="DEMO EXAMPLE — A fictional company announced an AI program to automate document review. It plans to invest 50 million rupees over two years, begin a pilot with two clients this quarter, and publish audited adoption results after the pilot. This sample is synthetic and is provided only to demonstrate claim extraction." /></label>
        <button type="submit" disabled={pending}>{pending ? 'Extracting…' : 'Analyze disclosure'}</button>
      </form>
      {error && <Notice error>{error}</Notice>}
    </Panel>
    <Panel title="Extracted claims" note={result?.filename || 'Imported documents are analyzed for this session.'}>
      {result?.relevance && <div className="cluster"><Tag kind="positive">{human(result.relevance.label)}</Tag><span className="muted">Confidence {(result.relevance.confidence * 100).toFixed(0)}% · {result.relevance.rationale}</span></div>}
      {!result ? <Notice>Submit a filing or excerpt to see traceable claims, relevance class, and rubric explanations.</Notice> :
        !highlight ? <Notice>No extractable AI claim was detected in the provided text.</Notice> :
        <>
          <label>Highlighted claim<select value={highlight.id} onChange={event => setActive(event.target.value)}>
            {result.claims.map(claim => <option key={claim.id} value={claim.id}>{claim.quote.slice(0,85)}</option>)}
          </select></label>
          <pre aria-label="Normalized disclosure with selected claim highlighted" className="source-document">{characters.slice(0, highlight.start).join('')}
            <mark>{characters.slice(highlight.start, highlight.end).join('')}</mark>{characters.slice(highlight.end).join('')}</pre>
          <ClaimBlock claim={highlight} score={result.scores.find(s => s.id === highlight.id)}/>
        </>}
    </Panel>
  </div>;
}

export function Review({ claims }: { claims: Claim[] }) {
  const [selected, setSelected] = useState(claims.find(claim => claim.ticker === 'WIPRO')?.id ?? claims[0]?.id ?? '');
  const [status, setStatus] = useState('');
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [version, bump] = useState(0);
  const reviews = useData<{ id: string; claim_id: string; reviewer: string; label: string; note: string }[]>('/api/annotations?refresh=' + version);
  const claim = claims.find(c => c.id === selected);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    try {
      await request('/api/annotations', { method: 'POST', body: JSON.stringify({ claim_id: selected, ...values }), headers: {'content-type': 'application/json'} });
      setStatus('Review recorded as a user submission awaiting adjudication.');
      setFailed(false);
      bump(v => v + 1);
    } catch (error) { setStatus((error as Error).message); setFailed(true); }
    finally { setBusy(false); }
  }
  return <div className="dual top">
    <Panel title="Review queue" note="Assess the source quotation, classification and modality.">
      <label>Claim<select value={selected} onChange={e => { setSelected(e.target.value); setStatus(''); }}>
        {claims.map(c => <option key={c.id} value={c.id}>{c.ticker} · {c.date} · {c.quote.slice(0, 52)}</option>)}</select></label>
      {claim && <ClaimBlock claim={claim} />}
      <form className="form" onSubmit={submit}><label>Reviewer ID<input required name="reviewer" maxLength={100} defaultValue="demo-reviewer" /></label>
        <label>Assessment<select name="label"><option value="accurate">Accurate</option><option value="needs_revision">Needs revision</option><option value="insufficient_context">Insufficient context</option></select></label>
        <label>Review note<textarea name="note" rows={3} maxLength={2400} defaultValue="Demo review: checked the quoted source against the proposed classification." /></label>
        <button disabled={busy || !selected} type="submit">Save review</button>
      </form>
      {status && <Notice error={failed}>{status}</Notice>}
    </Panel>
    <Panel title="Submitted reviews" note="Annotations are stored locally and await independent adjudication.">
      {reviews.error && <Notice error>{reviews.error}</Notice>}
      {!reviews.loading && !reviews.data?.length && !reviews.error && <Notice>No reviews have been submitted.</Notice>}
      {reviews.data?.map(item => <article className="claim" key={item.id}><Tag>{item.label.replaceAll('_',' ')}</Tag> <strong>{item.reviewer}</strong><p>{item.note}</p><small>{item.claim_id}</small></article>)}
    </Panel>
  </div>;
}
