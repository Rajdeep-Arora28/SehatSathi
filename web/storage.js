export const empty = () => ({ documents: [], claims: [], messages: [], members: [] })
export async function api(path, body, method = body ? 'POST' : 'GET') {
  const res = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: { 'X-SehatSathi': '1', ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw Object.assign(new Error('Request failed'), { status: res.status })
  return res.json()
}
function db() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('sehatsathi-private', 1)
    req.onupgradeneeded = () => req.result.createObjectStore('records')
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}
async function transaction(fn) {
  const connection = await db()
  try {
    return await new Promise((resolve, reject) => {
      const tx = connection.transaction('records', 'readwrite')
      const req = fn(tx.objectStore('records'), tx)
      tx.oncomplete = () => resolve(req.result)
      tx.onabort = () => reject(tx.error || new Error('conflict'))
    })
  } finally {
    connection.close()
  }
}
export async function openStorage(account) {
  if (!account)
    return {
      records: JSON.parse(sessionStorage.getItem('private-tab') || 'null') || empty(),
      async save(data) {
        sessionStorage.setItem('private-tab', JSON.stringify(data))
      },
    }
  const key = await crypto.subtle.importKey(
    'raw',
    Uint8Array.from(account.storage_key.match(/../g), (v) => parseInt(v, 16)),
    'AES-GCM',
    false,
    ['encrypt', 'decrypt'],
  )
  const id = account.device_namespace
  const old = await transaction((store) => store.get(id))
  const records = old
    ? JSON.parse(
        new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: old.iv }, key, old.data)),
      )
    : empty()
  let revision = old?.revision || 0
  return {
    records,
    async save(data) {
      const iv = crypto.getRandomValues(new Uint8Array(12))
      const encrypted = await crypto.subtle.encrypt(
        { name: 'AES-GCM', iv },
        key,
        new TextEncoder().encode(JSON.stringify(data)),
      )
      await transaction((store, tx) => {
        const found = store.get(id)
        found.onsuccess = () => {
          if ((found.result?.revision || 0) !== revision) {
            tx.abort()
            return
          }
          store.put({ iv, data: encrypted, revision: revision + 1 }, id)
        }
        return found
      })
      revision++
    },
    async erase() {
      await transaction((store) => store.delete(id))
    },
  }
}

export function download(name, rows) {
  const cell = (v) => {
    let text = String(v ?? '')
    if (/^\s*[=+@\-\t\r]/.test(text)) text = "'" + text
    return '"' + text.replaceAll('"', '""') + '"'
  }
  const blob = new Blob(['\ufeff' + rows.map((row) => row.map(cell).join(',')).join('\r\n')], {
    type: 'text/csv;charset=utf-8',
  })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 10000)
}
