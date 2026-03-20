import React from 'react'
import { Link, Cpu, Server } from 'lucide-react'
import { speedColor, speedLabel, loadPercent, loadBarColor } from '../utils/speed.js'

/**
 * LinkPanel — visualises a single hardware link and its port assignments.
 */
export default function LinkPanel({ link }) {
  const pct      = loadPercent(link.load)
  const barColor = loadBarColor(pct)

  return (
    <div className="card overflow-hidden">
      {/* Header */}
      <div className="card-header justify-between">
        <div className="flex items-center gap-2">
          <Link size={14} className="text-cyan-400" />
          <span className="font-mono text-sm font-bold text-white">Link #{link.link_id}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="label">Load</span>
          <span className="font-mono text-sm font-bold" style={{ color: barColor }}>
            {speedLabel(link.load)}
          </span>
        </div>
      </div>

      {/* Load bar */}
      <div className="px-5 pt-3 pb-1">
        <div className="h-1.5 rounded-full bg-bg-600 overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{ width: `${pct}%`, backgroundColor: barColor }}
          />
        </div>
        <div className="flex justify-between mt-1">
          <span className="font-mono text-[10px] text-slate-600">0G</span>
          <span className="font-mono text-[10px] text-slate-600">3.2T</span>
        </div>
      </div>

      {/* Ports on this link */}
      <div className="px-4 pb-4 space-y-1.5">
        {link.ports.map((port, i) => (
          <LinkPortRow key={i} port={port} />
        ))}
      </div>
    </div>
  )
}

function LinkPortRow({ port }) {
  if (port.type === 'standalone') {
    const c = speedColor(port.speed)
    return (
      <div className={`flex items-center justify-between px-3 py-1.5 rounded-lg ${c.bg} border ${c.border}`}>
        <div className="flex items-center gap-2">
          <Server size={12} className={c.text} />
          <span className="font-mono text-xs text-slate-300">SA Port #{port.sa_id}</span>
        </div>
        <span className={`font-mono text-xs font-bold ${c.text}`}>{speedLabel(port.speed)}</span>
      </div>
    )
  }

  // Group port
  const active = port.active
  const c = active ? speedColor(port.speed) : null

  return (
    <div
      className={`flex items-center justify-between px-3 py-1.5 rounded-lg border
        ${active ? `${c.bg} ${c.border}` : 'bg-bg-700/30 border-bg-600/30'}`}
    >
      <div className="flex items-center gap-2">
        <Cpu size={12} className={active ? c.text : 'text-slate-600'} />
        <span className={`font-mono text-xs ${active ? 'text-slate-300' : 'text-slate-600'}`}>
          Group {port.group_id} · P{port.port_index}
        </span>
      </div>
      <span className={`font-mono text-xs font-bold ${active ? c.text : 'text-slate-700'}`}>
        {active ? speedLabel(port.speed) : '—'}
      </span>
    </div>
  )
}
