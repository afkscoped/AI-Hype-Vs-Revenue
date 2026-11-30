 'use client';

import { useEffect, useRef, useState } from 'react';
import type { EChartsOption } from 'echarts';
import type { GraphData } from './types';

export function Chart({ option, label, height = 275 }: { option: EChartsOption; label: string; height?: number }) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let canceled = false;
    let dispose: (() => void) | undefined;
    void import('echarts').then(({ init }) => {
      if (canceled || !host.current) return;
      const chart = init(host.current);
      chart.setOption({
        animation: false,
        color: ['#087d70', '#5272a4', '#be7c3a', '#9e5c62'],
        textStyle: { fontFamily: 'system-ui' },
        ...option,
      }, true);
      const observer = new ResizeObserver(() => chart.resize());
      observer.observe(host.current);
      dispose = () => { observer.disconnect(); chart.dispose(); };
    });
    return () => { canceled = true; dispose?.(); };
  }, [option]);
  return <div ref={host} role="img" aria-label={label} style={{ width: '100%', height }} />;
}

export function Network({ graph }: { graph: GraphData }) {
  const host = useRef<HTMLDivElement>(null);
  const [selection, setSelection] = useState('');
  useEffect(() => {
    let canceled = false;
    let dispose: (() => void) | undefined;
    void import('cytoscape').then(({ default: cytoscape }) => {
      if (canceled || !host.current) return;
      const cy = cytoscape({
        container: host.current,
        elements: [...graph.nodes.map(data => ({ data })), ...graph.edges.map(data => ({ data }))],
        style: [
          { selector: 'node', style: { label: 'data(label)', 'font-size': 10, color: '#213948',
            'text-wrap': 'ellipsis', 'text-max-width': '105px', 'background-color': '#819eaa', width: 13, height: 13 } },
          { selector: 'node[kind = "company"]', style: { 'background-color': '#087d70', width: 26, height: 26 } },
          { selector: 'node[kind = "initiative"]', style: { 'background-color': '#d28e4e', width: 18, height: 18 } },
          { selector: 'node[kind = "partner"]', style: { 'background-color': '#5272a4', width: 20, height: 20 } },
          { selector: 'edge', style: { width: 1.25, 'line-color': '#8ca0ae', 'target-arrow-color': '#8ca0ae',
            'target-arrow-shape': 'triangle', 'curve-style': 'bezier' } },
          { selector: ':selected', style: { 'background-color': '#075951', 'line-color': '#075951' } },
        ],
        layout: { name: 'cose', animate: false, padding: 32, nodeRepulsion: () => 6500 },
      });
      cy.on('tap', 'node, edge', (ev) => setSelection(ev.target.data('label') || ev.target.data('relation')));
      const observer = new ResizeObserver(() => { cy.resize(); });
      observer.observe(host.current);
      dispose = () => { observer.disconnect(); cy.destroy(); };
    });
    return () => { canceled = true; dispose?.(); };
  }, [graph]);
  return <><div ref={host} className="graph" aria-label="Interactive graph of issuer, initiative, disclosure and evidence" />
    <p className="muted">{selection || 'Select a node or relationship. Drag nodes to inspect the connections.'}</p></>;
}
