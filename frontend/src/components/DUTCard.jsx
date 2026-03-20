import React, { useState } from 'react'
import { Trash2, ChevronDown, ChevronRight, Cpu, Server, Network } from 'lucide-react'
import PortSlot from './PortSlot.jsx'
import LinkPanel from './LinkPanel.jsx'
import { speedColor, speedLabel } from '../utils/speed.js'

/**
 * DUTCard — renders the full state of one DUT:
 *   • Ports Groups section (collapsible per group)
 *   • Stand-Alone Ports section
 *   • Links distribution section
 */
export default function DUTCard({ dut, onDelete, onAddPort, onRemovePort, loading }) {
  const [openGroups, setOpenGroups] = useState(
    Object.fromEntries(dut.groups.map((g) => [g.id, true]))
  )

  function toggleGroup(id) {
    setOpenGroups((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  const totalPorts      = dut.groups.reduce((s, g) => s + g.ports_number, 0)
  const activePorts     = dut.total_active_group_ports
  const totalLinkLoad   = Object.values(dut.links).reduce((s, l) => s + l.load, 0)

  return (
    <div className="card animate-slide-up">
      {/* ── DUT Header ─────────────────────────────────────── */}
      <div className="card-header justify-between">
        <div className="flex items-center gap-3">
          <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
          <span className="font-mono text-base font-bold text-white tracking-tight">
            DUT <span className="text-cyan-400">{dut.id}</span>
          </span>
        </div>

        <div className="flex items-center gap-4">
          {/* Summary stats */}
          <div className="hidden sm:flex items-center gap-4">
            <Stat label="Groups"   value={dut.groups.length} />
            <Stat label="SA Ports" value={dut.standalone_ports.length} />
            <Stat label="Active"   value={`${activePorts}/${totalPorts}`} />
            <Stat label="Load"     value={speedLabel(totalLinkLoad)} accent />
          </div>

          <button
            onClick={() => onDelete(dut.id)}
            disabled={loading}
            className="btn-danger flex items-center gap-1.5"
          >
            <Trash2 size={13} />
            Remove
          </button>
        </div>
      </div>

      <div className="p-5 grid grid-cols-1 xl:grid-cols-3 gap-6">

        {/* ── LEFT: Ports Groups ──────────────────────────── */}
        <div className="xl:col-span-2 space-y-4">
          <SectionTitle icon={<Cpu size={14} className="text-cyan-400" />} title="Ports Groups" />

          {dut.groups.length === 0 && (
            <p className="font-mono text-xs text-slate-600">No Ports Groups configured.</p>
          )}

          {dut.groups.map((group) => (
            <div key={group.id} className="bg-bg-700/40 rounded-xl border border-bg-600/60 overflow-hidden">
              {/* Group header */}
              <button
                onClick={() => toggleGroup(group.id)}
                className="w-full flex items-center justify-between px-4 py-2.5
                           hover:bg-bg-600/30 transition-colors"
              >
                <div className="flex items-center gap-3">
                  {openGroups[group.id]
                    ? <ChevronDown size={14} className="text-slate-400" />
                    : <ChevronRight size={14} className="text-slate-400" />
                  }
                  <span className="font-mono text-sm font-semibold text-slate-200">
                    Group #{group.id}
                  </span>
                  <span className="label">
                    {group.ports.filter((p) => p.active).length}/{group.ports_number} active
                  </span>
                </div>
                <div className="flex gap-1">
                  {group.ports.filter((p) => p.active).map((p) => {
                    const c = speedColor(p.speed)
                    return (
                      <span key={p.index} className={`tag ${c.bg} ${c.border} ${c.text} text-[10px]`}>
                        P{p.index}·{speedLabel(p.speed)}
                      </span>
                    )
                  })}
                </div>
              </button>

              {/* Port slots */}
              {openGroups[group.id] && (
                <div className="px-4 pb-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {group.ports.map((port) => (
                    <PortSlot
                      key={port.index}
                      port={port}
                      groupId={group.id}
                      dutId={dut.id}
                      onAdd={onAddPort}
                      onRemove={onRemovePort}
                      disabled={loading}
                    />
                  ))}
                </div>
              )}
            </div>
          ))}

          {/* Stand-Alone Ports */}
          {dut.standalone_ports.length > 0 && (
            <div>
              <SectionTitle icon={<Server size={14} className="text-teal-400" />} title="Stand-Alone Ports" />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-2">
                {dut.standalone_ports.map((sa) => {
                  const c = speedColor(sa.speed)
                  return (
                    <div
                      key={sa.id}
                      className={`flex items-center justify-between px-4 py-2.5 rounded-xl border ${c.bg} ${c.border}`}
                    >
                      <div className="flex items-center gap-2">
                        <Server size={14} className={c.text} />
                        <span className="font-mono text-sm text-slate-300">Port #{sa.id}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`font-mono text-sm font-bold ${c.text}`}>
                          {speedLabel(sa.speed)}
                        </span>
                        <span className="label">fixed</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          )}
        </div>

        {/* ── RIGHT: Links ──────────────────────────────────── */}
        <div className="space-y-3">
          <SectionTitle icon={<Network size={14} className="text-purple-400" />} title="Link Distribution" />
          {Object.values(dut.links)
            .sort((a, b) => Number(a.link_id) - Number(b.link_id))
            .map((link) => (
              <LinkPanel key={link.link_id} link={link} />
            ))}
        </div>

      </div>
    </div>
  )
}

function Stat({ label, value, accent }) {
  return (
    <div className="text-center">
      <p className="label">{label}</p>
      <p className={`font-mono text-sm font-bold ${accent ? 'text-cyan-400' : 'text-slate-200'}`}>{value}</p>
    </div>
  )
}

function SectionTitle({ icon, title }) {
  return (
    <div className="flex items-center gap-2 mb-2">
      {icon}
      <span className="font-mono text-xs font-semibold text-slate-400 uppercase tracking-widest">{title}</span>
    </div>
  )
}
