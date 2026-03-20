import React from 'react'
import { speedColor, speedLabel } from '../utils/speed.js'

/**
 * PortSlot — renders one port position inside a Ports Group.
 *
 * Speed badges are clickable:
 *   • Inactive port  → click any badge to activate at that speed
 *   • Active port    → click the active badge to deactivate;
 *                      click a different badge to switch speed
 *
 * Props:
 *   port         — PortStateDTO from backend
 *   groupId      — parent group id
 *   dutId        — parent DUT id
 *   onAdd(dutId, groupId, portIndex, speed) — callback
 *   onRemove(dutId, groupId, portIndex)     — callback
 *   disabled     — disable interactions (e.g. while loading)
 */
export default function PortSlot({ port, groupId, dutId, onAdd, onRemove, disabled }) {
  const activeColors = port.active ? speedColor(port.speed) : null

  function handleBadgeClick(speed) {
    if (disabled) return
    if (port.active && port.speed === speed) {
      onRemove(dutId, groupId, port.index)
    } else {
      onAdd(dutId, groupId, port.index, speed)
    }
  }

  return (
    <div
      className={`
        relative flex items-center justify-between gap-3 px-3 py-2
        rounded-lg border transition-all duration-200
        ${port.active
          ? `${activeColors.bg} ${activeColors.border}`
          : 'bg-bg-700/40 border-bg-600/50'}
      `}
    >
      {/* Port label */}
      <div className="flex items-center gap-2 shrink-0">
        <span className="font-mono text-xs text-slate-500">P{port.index}</span>
        {port.active ? (
          <span className={`tag ${activeColors.bg} ${activeColors.border} ${activeColors.text}`}>
            {speedLabel(port.speed)}
          </span>
        ) : (
          <span className="font-mono text-xs text-slate-600 italic">unset</span>
        )}
      </div>

      {/* Clickable speed badges */}
      {port.enabled_speeds.length > 0 && (
        <div className="hidden sm:flex items-center gap-1 flex-wrap justify-end flex-1">
          {port.enabled_speeds.map((s) => {
            const c      = speedColor(s)
            const isActive = port.active && port.speed === s
            return (
              <button
                key={s}
                onClick={() => handleBadgeClick(s)}
                disabled={disabled}
                title={
                  isActive
                    ? `Deactivate P${port.index}`
                    : `Set P${port.index} to ${speedLabel(s)}`
                }
                className={`
                  font-mono text-[10px] px-1.5 py-0.5 rounded border transition-all duration-150
                  ${c.bg} ${c.text} ${c.border}
                  ${disabled
                    ? 'opacity-40 cursor-not-allowed'
                    : isActive
                      ? 'opacity-100 ring-1 ring-white/30 cursor-pointer hover:opacity-80'
                      : 'opacity-50 cursor-pointer hover:opacity-100 hover:ring-1 hover:ring-white/20'
                  }
                `}
              >
                  {speedLabel(s)}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
