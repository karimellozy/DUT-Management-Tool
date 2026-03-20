import React, { useState, useEffect, useCallback } from 'react'
import { Activity, RefreshCw } from 'lucide-react'
import { listDUTs, getDUT, deleteDUT, addPort, removePort } from './api/client.js'
import ImportPanel from './components/ImportPanel.jsx'
import DUTCard from './components/DUTCard.jsx'
import { ToastContainer } from './components/Toast.jsx'

let toastCounter = 0

export default function App() {
  const [duts,    setDuts]    = useState([])
  const [loading, setLoading] = useState(false)
  const [toasts,  setToasts]  = useState([])

  // ── Toast helpers ───────────────────────────────────────────────────────────

  const pushToast = useCallback((message, type = 'success') => {
    const id = ++toastCounter
    setToasts((prev) => [...prev, { id, message, type }])
  }, [])

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  // ── Data fetching ───────────────────────────────────────────────────────────

  const fetchAll = useCallback(async () => {
    setLoading(true)
    try {
      const data = await listDUTs()
      setDuts(data)
    } catch (err) {
      pushToast(`Failed to fetch DUTs: ${err.message}`, 'error')
    } finally {
      setLoading(false)
    }
  }, [pushToast])

  useEffect(() => { fetchAll() }, [fetchAll])

  // ── DUT lifecycle ───────────────────────────────────────────────────────────

  async function handleDUTCreated(id) {
    pushToast(`DUT ${id} imported successfully.`, 'success')
    await fetchAll()
  }

  async function handleDelete(id) {
    setLoading(true)
    try {
      await deleteDUT(id)
      setDuts((prev) => prev.filter((d) => d.id !== id))
      pushToast(`DUT ${id} removed.`, 'warning')
    } catch (err) {
      pushToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  // ── Port operations — optimistic update via returned summary ────────────────

  async function handleAddPort(dutId, groupId, portIndex, speed) {
    setLoading(true)
    try {
      const updated = await addPort(dutId, groupId, portIndex, speed)
      updateDUT(updated)
      pushToast(
        `Port ${portIndex} on Group ${groupId} set to ${speed}G.`,
        'success'
      )
    } catch (err) {
      pushToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  async function handleRemovePort(dutId, groupId, portIndex) {
    setLoading(true)
    try {
      const updated = await removePort(dutId, groupId, portIndex)
      updateDUT(updated)
      pushToast(`Port ${portIndex} on Group ${groupId} removed.`, 'warning')
    } catch (err) {
      pushToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  function updateDUT(updated) {
    setDuts((prev) => prev.map((d) => (d.id === updated.id ? updated : d)))
  }

  // ── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="min-h-screen">
      {/* ── Top bar ──────────────────────────────────────────────────────────── */}
      <header className="sticky top-0 z-40 bg-bg-900/80 backdrop-blur border-b border-bg-600/50">
        <div className="max-w-[1600px] mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-cyan-600/20 border border-cyan-600/40 flex items-center justify-center">
              <Activity size={14} className="text-cyan-400" />
            </div>
            <div>
              <h1 className="font-mono text-sm font-bold text-white tracking-tight">
                DUT Port Manager
              </h1>
              <p className="font-mono text-[10px] text-slate-500 leading-none">
                Hardware Emulator · Port Group & Standalone Port Tool
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-bg-700 border border-bg-500">
              <span className="font-mono text-xs text-slate-400">
                {duts.length} DUT{duts.length !== 1 ? 's' : ''} loaded
              </span>
            </div>
            <button
              onClick={fetchAll}
              disabled={loading}
              className="btn-ghost flex items-center gap-1.5"
              title="Refresh"
            >
              <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      {/* ── Main content ─────────────────────────────────────────────────────── */}
      <main className="max-w-[1600px] mx-auto px-6 py-8 space-y-8">

        {/* Import panel always visible at top */}
        <ImportPanel
          onDUTCreated={handleDUTCreated}
          onError={(msg) => pushToast(msg, 'error')}
        />

        {/* DUT cards */}
        {duts.length === 0 && !loading && (
          <div className="flex flex-col items-center justify-center py-24 gap-4">
            <div className="w-16 h-16 rounded-2xl bg-bg-700 border border-bg-500 flex items-center justify-center">
              <Activity size={28} className="text-slate-600" />
            </div>
            <p className="font-mono text-sm text-slate-500">No DUTs loaded.</p>
            <p className="font-mono text-xs text-slate-600">
              Import a DUT using the panel above to get started.
            </p>
          </div>
        )}

        <div className="space-y-6">
          {duts.map((dut) => (
            <DUTCard
              key={dut.id}
              dut={dut}
              loading={loading}
              onDelete={handleDelete}
              onAddPort={handleAddPort}
              onRemovePort={handleRemovePort}
            />
          ))}
        </div>
      </main>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  )
}
