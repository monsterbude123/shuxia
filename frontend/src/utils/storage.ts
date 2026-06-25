export function readStorageBoolean(key: string, fallback = false): boolean {
  try {
    const v = localStorage.getItem(key)
    if (v === null) return fallback
    return v === "true" || v === "1"
  } catch { return fallback }
}

export function writeStorageBoolean(key: string, value: boolean): void {
  try { localStorage.setItem(key, String(value)) } catch { /* localStorage unavailable */ }
}

export function readStorageString(key: string, fallback = ""): string {
  try { return localStorage.getItem(key) ?? fallback } catch { return fallback }
}

export function writeStorageString(key: string, value: string): void {
  try { localStorage.setItem(key, value) } catch { /* localStorage unavailable */ }
}
