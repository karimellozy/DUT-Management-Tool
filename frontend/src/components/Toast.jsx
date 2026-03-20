import React, { useEffect } from 'react'
import { CheckCircle, AlertTriangle, XCircle, X } from 'lucide-react'

// ─── Helpers ────────────────────────────────────────────────────────────────

function formatMessage(message) {
  if (typeof message === 'string') return message
  try { return JSON.stringify(message, null, 2) } catch { return String(message) }
}

// ─── Small auto-dismissing toast (success / warning) ────────────────────────

const TOAST_STYLES = {
  success: { border: 'border-emerald-700/50', icon: <CheckCircle size={15} className="text-emerald-400 shrink-0" /> },
  warning: { border: 'border-amber-700/50',   icon: <AlertTriangle size={15} className="text-amber-400 shrink-0" /> },
}

function Toast({ id, type, message, onDismiss }) {
  useEffect(() => {
    const t = setTimeout(() => onDismiss(id), 4000)
    return () => clearTimeout(t)
  }, [id, onDismiss])

  const { border, icon } = TOAST_STYLES[type] ?? TOAST_STYLES.success
  const lines = formatMessage(message).split('\n')

  return (
    <div className={`flex items-start gap-3 bg-bg-700 border ${border}
                     rounded-xl px-4 py-3 shadow-2xl w-[22rem] max-w-[90vw] animate-slide-up`}>
      <span className="mt-0.5 shrink-0">{icon}</span>
      <div className="flex-1 min-w-0">
        {lines.map((line, i) => (
          <p key={i} className="text-sm text-slate-200 leading-snug break-words">{line}</p>
        ))}
      </div>
      <button
        onClick={() => onDismiss(id)}
        className="text-slate-500 hover:text-slate-300 transition-colors shrink-0 mt-0.5"
        aria-label="Dismiss"
      >
        <X size={14} />
      </button>
    </div>
  )
}

// ─── Centred error modal (manual close, no auto-dismiss) ─────────────────────

function ErrorModal({ errors, onDismiss }) {
  if (errors.length === 0) return null

  // Close on backdrop click
  function handleBackdrop(e) {
    if (e.target === e.currentTarget) onDismiss(errors[0].id)
  }

  // Always show the oldest pending error; user dismisses one at a time
  const { id, message } = errors[0]
  const lines = formatMessage(message).split('\n')
  const remaining = errors.length - 1

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
      onClick={handleBackdrop}
    >
      <div className="bg-bg-800 border border-red-700/60 rounded-2xl shadow-2xl
                      w-full max-w-md mx-4 overflow-hidden animate-slide-up">
        {/* Header */}
        <div className="flex items-center gap-3 px-5 py-4 border-b border-red-900/40 bg-red-950/30">
          <XCircle size={18} className="text-red-400 shrink-0" />
          <span className="font-mono text-sm font-semibold text-red-300 flex-1">Error</span>
          {remaining > 0 && (
            <span className="font-mono text-xs text-slate-500">{remaining} more</span>
          )}
          <button
            onClick={() => onDismiss(id)}
            className="text-slate-500 hover:text-slate-300 transition-colors"
            aria-label="Close"
          >
            <X size={16} />
          </button>
        </div>

        {/* Message */}
        <div className="px-5 py-5">
          {lines.map((line, i) => (
            <p key={i} className="text-sm text-slate-200 leading-relaxed break-words">{line}</p>
          ))}
        </div>

        {/* Footer */}
        <div className="px-5 pb-5 flex justify-end">
          <button
            onClick={() => onDismiss(id)}
            className="btn-primary px-6"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}

// ─── Container (routes errors → modal, others → corner toasts) ───────────────

export function ToastContainer({ toasts, onDismiss }) {
  const errors  = toasts.filter((t) => t.type === 'error')
  const notices = toasts.filter((t) => t.type !== 'error')

  return (
    <>
      <ErrorModal errors={errors} onDismiss={onDismiss} />

      <div className="fixed bottom-6 right-6 z-40 flex flex-col gap-2 pointer-events-none">
        {notices.map((t) => (
          <div key={t.id} className="pointer-events-auto">
            <Toast {...t} onDismiss={onDismiss} />
          </div>
        ))}
      </div>
    </>
  )
}
