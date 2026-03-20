/**
 * utils/fileParser.js — Read and validate JSON files uploaded by the user.
 */

/** Parse a File object as JSON. Throws a descriptive Error on failure. */
export async function parseJSONFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      try {
        const parsed = JSON.parse(e.target.result)
        resolve(parsed)
      } catch {
        reject(new Error(`"${file.name}" is not valid JSON.`))
      }
    }
    reader.onerror = () => reject(new Error(`Failed to read "${file.name}".`))
    reader.readAsText(file)
  })
}

/**
 * Basic client-side sanity-check on the DUT config JSON.
 * Full validation is done server-side; this just gives early feedback.
 */
export function validateDUTConfig(obj) {
  if (typeof obj !== 'object' || obj === null)
    throw new Error('DUT config must be a JSON object.')
  if (!Array.isArray(obj.ports_groups) && !Array.isArray(obj.stand_alone_ports))
    throw new Error('DUT config must contain "ports_groups" or "stand_alone_ports".')
}

/**
 * Basic client-side sanity-check on the link distribution JSON.
 */
export function validateLinkDist(obj) {
  if (typeof obj !== 'object' || obj === null)
    throw new Error('Link distribution must be a JSON object.')
  const keys = Object.keys(obj)
  if (keys.length === 0)
    throw new Error('Link distribution must contain at least one link entry.')
}
