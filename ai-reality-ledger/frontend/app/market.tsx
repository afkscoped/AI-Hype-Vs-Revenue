'use client';

import { useState } from 'react';
import type { Finance, Market } from './types';
import { Chart } from './visuals';
import { API, decimal, Explain, human, Notice, Panel, pct, Tag } from './shared';

export function MarketCurve({ finance, height = 290 }: { finance: Finance; height?: number }) {
  if (!finance.path.length) return <Notice>No events have a complete event-path window.</Notice>;
  return <Chart label="Balanced cumulative average abnormal returns" height={height} option={{
    grid: { left: 57, right: 25, top: 24, bottom: 42 },
    tooltip: { trigger: 'axis', valueFormatter: item => Number(item).toFixed(2) + '%' },
    xAxis: { type: 'category', data: finance.path.map(row => row.day), name: 'Trading day', nameLocation: 'middle', nameGap: 28 },
    yAxis: { type: 'value', axisLabel: { formatter: '{value}%' }, splitLine: { lineStyle: { color: '#e8eef2' } } },
    series: [{ type: 'line', name: 'CAAR', showSymbol: false, data: finance.path.map(row => row.mean == null ? null : row.mean * 100),
      lineStyle: { width: 3 }, areaStyle: { color: 'rgba(8,125,112,.10)' }, markLine: { symbol: 'none', label: { show: false }, data: [{xAxis: 0}] } }],
  }} />;
}

export function MarketEvent({ market }: { market: Market | null }) {
  const [selectedWindow, setSelectedWindow] = useState('primary');
  if (!market) return <Notice>This announcement has no eligible fitted market model in the snapshot.</Notice>;
  return <>
    <Panel title="Announcement-window market reaction" note={'NIFTY 50 market model · ' + market.event_date}>
      <Notice>How to read this: CAR sums returns unexplained by the benchmark over the selected trading window. Positive means the stock outperformed the model; negative means underperformance. It does not establish causation.</Notice>
      <div className="filters">
        <label>Active window<select value={selectedWindow} onChange={e => setSelectedWindow(e.target.value)}>
          {Object.keys(market.windows).map(k => <option key={k} value={k}>{human(k)}</option>)}
        </select></label>
      </div>
      <div className="stats small">
        <div><span>{human(selectedWindow)} CAR</span><strong>{pct(market.windows[selectedWindow])}</strong></div>
        <div><span>Next-session primary CAR</span><strong>{pct(market.alternate_primary)}</strong></div>
        <div><span>Estimation observations</span><strong>{market.estimation_n}</strong></div>
        <div><span>Day-zero volume ratio</span><strong>{decimal(market.volume_ratio_day_zero, 2)}{market.volume_ratio_day_zero != null && '×'}</strong></div>
      </div>
      <div className="cluster">
        <Tag kind="caution">{human(market.timing)}</Tag>
        {market.same_day_count > 1 && <Tag kind="caution">Shared date · {market.same_day_count} events</Tag>}
        {market.overlap && <Tag kind="caution">Same-issuer overlap</Tag>}
        {market.corporate_flags.map(flag => <Tag key={flag.date} kind="caution">{flag.date} · {flag.types.map(human).join(', ')}</Tag>)}
        <a className="quiet-button" href={API + '/api/exports/event_returns.csv'}>Export event returns CSV</a>
      </div>
      <Chart label="Abnormal return and cumulative abnormal return for this event" option={{
        tooltip: { trigger: 'axis', valueFormatter: item => Number(item).toFixed(2) + '%' },
        legend: { data: ['Daily AR', 'Cumulative AR'] }, grid: { left: 55, right: 22, bottom: 36 },
        xAxis: { type: 'category', data: market.path.map(p => p.day) }, yAxis: { type: 'value', axisLabel: { formatter: '{value}%' } },
        series: [{ name: 'Daily AR', type: 'bar', data: market.path.map(p => p.ar == null ? null : p.ar * 100) },
          { name: 'Cumulative AR', type: 'line', showSymbol: false, data: market.path.map(p => p.car == null ? null : p.car * 100) }],
      }} />
      <p className="muted">Expected return = {decimal(market.alpha * 100, 4)}% + {decimal(market.beta, 3)} × benchmark return. AR = actual − expected. CAR sums the daily abnormal returns.</p>
      <Explain title="What the event-study model uses"><dl className="checks"><div><dt>Estimation period</dt><dd>{market.estimation_n} earlier trading sessions ([-130, -11]) fit the stock-to-NIFTY 50 OLS model.</dd></div><div><dt>Event timing</dt><dd>{human(market.timing)}. The announcement date is mapped to the trading calendar before returns are calculated.</dd></div><div><dt>Confounds and overlap</dt><dd>Badges above flag same-day events, same-issuer overlap, and recorded corporate actions as interpretation warnings.</dd></div></dl></Explain>
    </Panel>
    <Panel title="Daily return observations">
      <div className="scroll"><table><thead><tr><th>Day</th><th>Session</th><th>Stock</th><th>Index</th><th>Expected</th><th>AR</th><th>CAR from −10</th><th>Volume ratio</th></tr></thead>
        <tbody>{market.path.map(row => <tr key={row.day}><td>{row.day}</td><td>{row.date}</td><td>{pct(row.stock_return)}</td><td>{pct(row.benchmark_return)}</td><td>{pct(row.expected)}</td><td>{pct(row.ar)}</td><td>{pct(row.car)}</td><td>{decimal(row.relative_volume, 2)}</td></tr>)}</tbody></table></div>
    </Panel>
  </>;
}

export function Statistics({ finance }: { finance: Finance }) {
  return <>
    <Notice>{finance.inference}. {finance.regression.reason}</Notice>
    <Panel title="Window statistics & hypothesis tests" note="Return figures are in percentage points. Parametric, rank, correlation-adjusted, and Holm-corrected p-values are reference diagnostics.">
      <div className="scroll"><table><thead><tr><th>Window</th><th>N</th><th>Mean CAR</th><th>Median</th><th>Wins</th><th>t interval</th><th>Bootstrap CI</th><th>t p</th><th>BMP p</th><th>KP p</th><th>Holm p</th><th>Sign p</th><th>Wilcoxon p</th></tr></thead>
        <tbody>{Object.entries(finance.windows).map(([label, row]) => <tr key={label}><td>{human(label)}</td><td>{row.n}</td><td>{pct(row.mean)}</td><td>{pct(row.median)}</td><td>{row.wins}</td><td>{row.reference_interval ? row.reference_interval.map(pct).join(' to ') : '—'}</td><td>{row.bootstrap_mean_interval ? row.bootstrap_mean_interval.map(pct).join(' to ') : '—'}</td><td>{decimal(row.reference_t_p, 3)}</td><td>{decimal(row.bmp_p, 3)}</td><td>{decimal(row.kp_adjusted_p, 3)}</td><td>{decimal(row.holm_adjusted_p, 3)}</td><td>{decimal(row.reference_sign_p, 3)}</td><td>{decimal(row.reference_wilcoxon_p, 3)}</td></tr>)}</tbody></table></div>
      {finance.corrado_primary_p != null && <p className="muted">Corrado nonparametric rank test p-value (primary [-1,+1]): <strong>{decimal(finance.corrado_primary_p, 4)}</strong></p>}
    </Panel>

    {finance.group_tests && finance.group_tests.length > 0 && <Panel title="Subgroup comparison tests (Welch t & Mann–Whitney U)" note="Two-sided exploratory comparisons across disclosure substance and sector.">
      <div className="scroll"><table><thead><tr><th>Comparison</th><th>n (A / B)</th><th>Mean A</th><th>Mean B</th><th>Diff</th><th>Welch p</th><th>Mann–Whitney p</th><th>Status</th></tr></thead>
        <tbody>{finance.group_tests.map(g => <tr key={g.comparison}><td>{g.comparison}</td><td>{g.n_a} / {g.n_b}</td><td>{pct(g.mean_a)}</td><td>{pct(g.mean_b)}</td><td>{pct(g.diff)}</td><td>{decimal(g.welch_p, 3)}</td><td>{decimal(g.mann_whitney_p, 3)}</td><td>{human(g.status)}</td></tr>)}</tbody></table></div>
    </Panel>}

    {finance.regression.models && finance.regression.models.length > 0 && <Panel title="Nested OLS regression specifications (HC3 robust SEs)" note={'Status: ' + human(finance.regression.status) + '. ' + finance.regression.reason}>
      {finance.regression.models.map(m => <details key={m.model} open={m.model.startsWith('Model 3')}>
        <summary>{m.model} · N={m.n} · R²={decimal(m.r2, 4)} · Adj R²={decimal(m.adj_r2, 4)} · F p={decimal(m.f_p, 4)} ({human(m.status)})</summary>
        {m.coefficients && <div className="scroll"><table><thead><tr><th>Term</th><th>Estimate</th><th>SE (HC3)</th><th>t</th><th>p</th><th>95% CI</th><th>VIF</th></tr></thead>
          <tbody>{m.coefficients.map(c => <tr key={c.term}><td>{c.term}</td><td>{decimal(c.estimate, 5)}</td><td>{decimal(c.se_hc3, 5)}</td><td>{decimal(c.t, 3)}</td><td>{decimal(c.p, 4)}</td><td>{decimal(c.ci_low, 4)} to {decimal(c.ci_high, 4)}</td><td>{decimal(c.vif, 2)}</td></tr>)}</tbody></table></div>}
      </details>)}
    </Panel>}

    <div className="dual top"><Panel title="Event-day attention" note="Relative volume and standardized log-volume compared with the estimation period."><div className="stats small"><div><span>Mean day-zero ratio</span><strong>{decimal(finance.volume.day_zero_ratio.mean, 2)}×</strong></div><div><span>Mean std. log-volume</span><strong>{decimal(finance.volume.day_zero_std_log?.mean, 2)}</strong></div><div><span>Events with volume data</span><strong>{finance.volume.day_zero_ratio.n}</strong></div></div><Explain title="How to interpret volume"><p>A ratio above 1 (or positive standardized log-volume) means event-day volume exceeded that issuer’s estimation-period baseline.</p></Explain></Panel><Panel title="Dependence diagnostics"><dl className="checks"><div><dt>Unique firms</dt><dd>{finance.dependence.unique_firms}</dd></div><div><dt>Unique event dates</dt><dd>{finance.dependence.unique_event_dates}</dd></div><div><dt>Events sharing a date</dt><dd>{finance.dependence.shared_date_events}</dd></div><div><dt>Same-issuer overlaps</dt><dd>{finance.dependence.same_issuer_overlaps}</dd></div><div><dt>Strict clean events</dt><dd>{finance.dependence.clean_events}</dd></div></dl></Panel></div>
    <Panel title="Primary-window robustness & sensitivity" note={'Clean cohort · ' + finance.clean_n + ' events'}>
      <div className="scroll"><table><thead><tr><th>Specification</th><th>Events</th><th>Mean CAR</th><th>Median CAR</th></tr></thead><tbody>{Object.entries(finance.sensitivity).flatMap(([label, row]) =>
        Array.isArray(row) ? row.map(item => <tr key={item.ticker}><td>Leave-one-out: {item.ticker}</td><td>{item.n}</td><td>{pct(item.mean)}</td><td>{pct(item.median)}</td></tr>)
          : [<tr key={label}><td>{human(label)}</td><td>{row.n}</td><td>{pct(row.mean)}</td><td>{pct(row.median)}</td></tr>])}</tbody></table></div>
    </Panel>
  </>;
}
