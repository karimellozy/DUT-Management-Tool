import React, { useState, useRef } from 'react'
import { Upload, FileJson, Plus, Loader2 } from 'lucide-react'
import { createDUT } from '../api/client.js'
import { parseJSONFile, validateDUTConfig, validateLinkDist } from '../utils/fileParser.js'

/**
 * ImportPanel — lets the user drop / browse two JSON files and create a DUT.
 */
export default function ImportPanel({ onDUTCreated, onError }) {
  const [configFile, setConfigFile]   = useState(null)
  const [distFile,   setDistFile]     = useState(null)
  const [loading,    setLoading]      = useState(false)

  const configRef = useRef()
  const distRef   = useRef()

  function FileDropZone({ label, hint, file, onFile, inputRef }) {
    const [dragging, setDragging] = useState(false)

    function handleDrop(e) {
      e.preventDefault()
      setDragging(false)
      const f = e.dataTransfer.files[0]
      if (f) onFile(f)
    }

    return (
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`
          relative flex flex-col items-center justify-center gap-2 p-6
          rounded-xl border-2 border-dashed cursor-pointer transition-all duration-200
          ${dragging || file
            ? 'border-cyan-500 bg-cyan-950/20'
            : 'border-bg-500 bg-bg-700/50 hover:border-bg-400 hover:bg-bg-700'}
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".json,application/json"
          className="hidden"
          onChange={(e) => e.target.files[0] && onFile(e.target.files[0])}
        />

        {file ? (
          <>
            <FileJson size={28} className="text-cyan-400" />
            <p className="font-mono text-sm text-cyan-300 text-center">{file.name}</p>
            <p className="label">{label}</p>
          </>
        ) : (
          <>
            <Upload size={24} className="text-slate-500" />
            <p className="font-sans text-sm font-medium text-slate-300">{label}</p>
            <p className="font-mono text-xs text-slate-500 text-center">{hint}</p>
          </>
        )}
      </div>
    )
  }

  async function handleImport() {
    if (!configFile || !distFile) return
    setLoading(true)
    try {
      const [cfg, dist] = await Promise.all([
        parseJSONFile(configFile),
        parseJSONFile(distFile),
      ])
      validateDUTConfig(cfg)
      validateLinkDist(dist)
      const result = await createDUT(cfg, dist)
      onDUTCreated(result.id)
      setConfigFile(null)
      setDistFile(null)
    } catch (err) {
      onError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card animate-fade-in">
      <div className="card-header">
        <Plus size={16} className="text-cyan-400" />
        <span className="font-mono text-sm font-semibold text-slate-200">Import New DUT</span>
      </div>

      <div className="p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FileDropZone
            label="DUT Configuration"
            hint="ports_groups + stand_alone_ports"
            file={configFile}
            onFile={setConfigFile}
            inputRef={configRef}
          />
          <FileDropZone
            label="Link Distribution"
            hint="link → port references"
            file={distFile}
            onFile={setDistFile}
            inputRef={distRef}
          />
        </div>

        <button
          onClick={handleImport}
          disabled={!configFile || !distFile || loading}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          {loading
            ? <><Loader2 size={16} className="animate-spin" /> Importing…</>
            : <><Plus size={16} /> Import DUT</>
          }
        </button>

        {/* Example JSON links */}
        <p className="font-mono text-xs text-slate-500 text-center">
          No files yet?{' '}
          <button
            className="text-cyan-500 hover:text-cyan-400 underline"
            onClick={() => downloadExamples()}
          >
            Download example JSONs
          </button>
        </p>
      </div>
    </div>
  )
}

function downloadExamples() {
  const config = {
    ports_groups: [
      {
        id: 1, ports_number: 4,
        ports_1600G_enabled: [0,0,0,0],
        ports_800G_enabled:  [0,0,0,1],
        ports_400G_enabled:  [0,1,1,1],
        ports_200G_enabled:  [0,1,1,1],
        ports_100G_enabled:  [1,1,1,1],
      },
      {
        id: 2, ports_number: 2,
        ports_1600G_enabled: [1,1],
        ports_800G_enabled:  [0,1],
        ports_400G_enabled:  [1,0],
        ports_200G_enabled:  [0,0],
        ports_100G_enabled:  [0,0],
      },
    ],
    stand_alone_ports: [
      { id: 3, speed: 1600 },
      { id: 4, speed: 200  },
    ],
  }

  const dist = {
    "1": ["ports_groups[0].ports_number[0]","ports_groups[0].ports_number[2]","stand_alone_ports[0]"],
    "2": ["ports_groups[0].ports_number[1]","ports_groups[0].ports_number[3]"],
    "3": ["ports_groups[1].ports_number[0]"],
    "4": ["ports_groups[1].ports_number[1]","stand_alone_ports[1]"],
  }

  downloadJSON('dut_config.json', config)
  setTimeout(() => downloadJSON('link_distribution.json', dist), 300)
}

function downloadJSON(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const a    = document.createElement('a')
  a.href     = URL.createObjectURL(blob)
  a.download = filename
  a.click()
}
