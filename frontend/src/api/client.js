/**
 * api/client.js — Centralised fetch wrapper for the FastAPI backend.
 * All endpoints return the parsed JSON body or throw an Error with
 * the backend's "detail" message.
 */

const BASE = '/api'

function formatErrorDetail(detail) {
  if (detail == null) return null
  if (typeof detail === 'string') return detail

  if (Array.isArray(detail)) {
    return detail
      .map((item) => formatErrorDetail(item))
      .filter(Boolean)
      .join('\n')
  }

  if (typeof detail === 'object') {
    if ('msg' in detail) {
      const loc = Array.isArray(detail.loc)
        ? detail.loc.filter((s) => s !== 'body').join(' -> ')
        : ''
      return loc ? `${loc}: ${detail.msg}` : String(detail.msg)
    }

    if ('detail' in detail) {
      return formatErrorDetail(detail.detail)
    }

    try {
      return JSON.stringify(detail, null, 2)
    } catch {
      return String(detail)
    }
  }

  return String(detail)
}

async function request(method, path, body) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  }
  if (body !== undefined) opts.body = JSON.stringify(body)

  const res = await fetch(`${BASE}${path}`, opts)

  let data
  try {
    data = await res.json()
  } catch {
    data = null
  }

  if (!res.ok) {
    const msg = formatErrorDetail(data?.detail ?? data) || `HTTP ${res.status}`
    throw new Error(msg)
  }
  return data
}

// ── DUT CRUD ─────────────────────────────────────────────────────────────────

/** Import a new DUT from config + link distribution objects. */
export async function createDUT(dutConfig, linkDistribution) {
  return request('POST', '/duts', {
    dut_config: dutConfig,
    link_distribution: linkDistribution,
  })
}

/** Fetch all loaded DUTs with full state. */
export async function listDUTs() {
  return request('GET', '/duts')
}

/** Fetch a single DUT by ID. */
export async function getDUT(id) {
  return request('GET', `/duts/${id}`)
}

/** Delete (unload) a DUT. */
export async function deleteDUT(id) {
  return request('DELETE', `/duts/${id}`)
}

// ── Port operations ───────────────────────────────────────────────────────────

/**
 * Dynamically add a port to a Ports Group.
 * Returns the updated DUT summary.
 */
export async function addPort(dutId, groupId, portIndex, speed) {
  return request('POST', `/duts/${dutId}/ports/add`, {
    group_id: groupId,
    port_index: portIndex,
    speed,
  })
}

/**
 * Remove an active port from a Ports Group.
 * Returns the updated DUT summary.
 */
export async function removePort(dutId, groupId, portIndex) {
  return request('POST', `/duts/${dutId}/ports/remove`, {
    group_id: groupId,
    port_index: portIndex,
  })
}
