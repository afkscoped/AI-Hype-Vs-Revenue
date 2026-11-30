 'use client';

import type { Finance, Market } from './types';
import { Chart } from './visuals';
import { decimal, human, Notice, Panel, pct, Tag } from './shared';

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
  if (!market) return <Notice>This announcement has no eligible fitted market model in the snapshot.</Notice>;
  return <>
    <Panel title="Announcement-window market reaction" note={'NIFTY 50 market model · ' + market.event_date}>
      <div className="stats small">
        <div><span>CAR [-1,+1]</span><strong>{pct(market.windows.primary)}</strong></div>
        <div><span>Next-session CAR</span><strong>{pct(market.alternate_primary)}</strong></div>
        <div><span>Estimation observations</span><strong>{market.estimation_n}</strong></div>
        <div><span>Day-zero volume ratio</span><strong>{decimal(market.volume_ratio_day_zero, 2)}{market.volume_ratio_day_zero != null && '×'}</strong></div>
      </div>
      <div className="cluster">
        <Tag kind="caution">{human(market.timing)}</Tag>
        {market.same_day_count > 1 && <Tag kind="caution">Shared date · {market.same_day_count} events</Tag>}
        {market.overlap && <Tag kind="caution">Same-issuer overlap</Tag>}
        {market.corporate_flags.map(flag => <Tag key={flag.date} kind="caution">{flag.date} · {flag.types.map(human).join(', ')}</Tag>)}
      </div>
      <Chart label="Abnormal return and cumulative abnormal return for this event" option={{
        tooltip: { trigger: 'axis', valueFormatter: item => Number(item).toFixed(2) + '%' },
        legend: { data: ['Daily AR', 'Cumulative AR'] }, grid: { left: 55, right: 22, bottom: 36 },
        xAxis: { type: 'category', data: market.path.map(p => p.day) }, yAxis: { type: 'value', axisLabel: { formatter: '{value}%' } },
        series: [{ name: 'Daily AR', type: 'bar', data: market.path.map(p => p.ar == null ? null : p.ar * 100) },
          { name: 'Cumulative AR', type: 'line', showSymbol: false, data: market.path.map(p => p.car == null ? null : p.car * 100) }],
      }} />
      <p className="muted">Expected return = {decimal(market.alpha * 100, 4)}% + {decimal(market.beta, 3)} × benchmark return. AR = actual − expected. CAR sums the daily abnormal returns.</p>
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
    <Panel title="Window statistics" note="Return figures are in percentage points.">
      <div className="scroll"><table><thead><tr><th>Window</th><th>Events</th><th>Mean CAR</th><th>Median CAR</th><th>Positive</th><th>95% independence-reference interval</th></tr></thead>
        <tbody>{Object.entries(finance.windows).map(([label, row]) => <tr key={label}><td>{human(label)}</td><td>{row.n}</td><td>{pct(row.mean)}</td><td>{pct(row.median)}</td><td>{row.wins}</td><td>{row.reference_interval ? row.reference_interval.map(pct).join(' to ') : '—'}</td></tr>)}</tbody></table></div>
    </Panel>
    <Panel title="Primary-window sensitivity" note={'Clean cohort · ' + finance.clean_n + ' events'}>
      <div className="scroll"><table><thead><tr><th>Specification</th><th>Events</th><th>Mean CAR</th></tr></thead><tbody>{Object.entries(finance.sensitivity).flatMap(([label, row]) =>
        Array.isArray(row) ? row.map(item => <tr key={item.ticker}><td>Exclude {item.ticker}</td><td>{item.n}</td><td>{pct(item.mean)}</td></tr>)
          : [<tr key={label}><td>{human(label)}</td><td>{row.n}</td><td>{pct(row.mean)}</td></tr>])}</tbody></table></div>
    </Panel>
  </>;
}
