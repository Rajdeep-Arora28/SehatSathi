import { createWorker } from 'tesseract.js'

const MAX_PIXELS = 24000000
const POINTS = 1950
const url = new URL('/assets/', location.origin).href

function lines(items) {
  const rows = []
  let y = null
  for (const item of items) {
    if (!item.str) continue
    const level = item.transform[5]
    if (y === null || Math.abs(y - level) > 3) rows.push([])
    rows.at(-1).push(item.str.trim())
    y = item.hasEOL ? null : level
  }
  return rows.map((r) => r.join(' ')).join('\n')
}

export async function readDocument(file, progress) {
  if (!file.size || file.size > 8 * 1024 * 1024) throw Error('size')
  const bytes = new Uint8Array(await file.arrayBuffer())
  const fingerprint = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))]
    .map((v) => v.toString(16).padStart(2, '0'))
    .join('')
  const pages = []
  let worker, task
  async function scan(canvas) {
    progress('scan', pages.length + 1)
    worker ??= await createWorker('eng', 1, {
      workerPath: url + 'ocr.js',
      workerBlobURL: false,
      corePath: url + 'ocr-core.js',
      langPath: url.slice(0, -1),
      cacheMethod: 'none',
      errorHandler: () => {},
      logger: (m) => {
        if (m.status === 'recognizing text') progress('scan', pages.length + 1, Math.round(m.progress * 100))
      },
    })
    const result = await worker.recognize(canvas)
    return result.data.text
  }
  try {
    if (/\.pdf$/i.test(file.name)) {
      const pdf = await import('/assets/pdf.min.mjs')
      pdf.GlobalWorkerOptions.workerSrc = url + 'pdf.worker.min.mjs'
      task = pdf.getDocument({
        data: bytes,
        isEvalSupported: false,
        maxImageSize: MAX_PIXELS,
        enableXfa: false,
        cMapUrl: url + 'cmaps/',
        cMapPacked: true,
        standardFontDataUrl: url + 'standard_fonts/',
        wasmUrl: url + 'wasm/',
      })
      const doc = await task.promise
      if (doc.numPages > 30) throw Error('pages')
      for (let i = 1; i <= doc.numPages; i++) {
        progress('page', i, doc.numPages)
        const page = await doc.getPage(i)
        let text = lines((await page.getTextContent()).items)
        if (text.trim().length < 12) {
          const base = page.getViewport({ scale: 1 })
          const viewport = page.getViewport({
            scale: Math.min(3, POINTS / Math.max(base.width, base.height)),
          })
          const canvas = document.createElement('canvas')
          canvas.width = Math.ceil(viewport.width)
          canvas.height = Math.ceil(viewport.height)
          await page.render({ canvasContext: canvas.getContext('2d'), viewport }).promise
          text = await scan(canvas)
        }
        pages.push(text)
        page.cleanup()
      }
    } else if (/\.(png|jpe?g)$/i.test(file.name)) {
      const photo = await createImageBitmap(file)
      try {
        if (photo.width * photo.height > MAX_PIXELS) throw Error('pixels')
        const scale = Math.min(2, POINTS / Math.max(photo.width, photo.height))
        const canvas = document.createElement('canvas')
        canvas.width = photo.width * scale
        canvas.height = photo.height * scale
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = 'white'
        ctx.fillRect(0, 0, canvas.width, canvas.height)
        ctx.drawImage(photo, 0, 0, canvas.width, canvas.height)
        pages.push(await scan(canvas))
      } finally {
        photo.close()
      }
    } else if (/\.(txt|md|csv)$/i.test(file.name)) {
      const text = new TextDecoder('utf-8', { fatal: true }).decode(bytes)
      if (text.includes('\0')) throw Error('invalid')
      pages.push(text)
    } else throw Error('invalid')
    if (!pages.join('').trim()) throw Error('empty')
    if (pages.join('').length > 220000) throw Error('long')
    return { pages, fingerprint }
  } finally {
    await worker?.terminate()
    await task?.destroy()
  }
}
