import { createHash } from 'node:crypto'
import { build, context } from 'esbuild'
import { mkdir, copyFile, cp, readFile, writeFile } from 'node:fs/promises'
const out = 'dist/assets'
await mkdir(out, { recursive: true })
const copy = (from, to) => copyFile(from, out + '/' + to)
await copyFile('index.html', 'dist/index.html')
for (const file of ['family.webp', 'mark.svg']) await copy(file, file)
for (const [family, subset, style] of [
  ['dm-sans', 'latin', 'normal'],
  ['fraunces', 'latin', 'normal'],
  ['fraunces', 'latin', 'italic'],
  ['noto-sans-devanagari', 'devanagari', 'normal'],
]) {
  const dir = 'node_modules/@fontsource-variable/' + family
  await copy(
    dir + '/files/' + family + '-' + subset + '-wght-' + style + '.woff2',
    family + '-' + style + '.woff2',
  )
  await copy(dir + '/LICENSE', family + '-license.txt')
}
const pdf = 'node_modules/pdfjs-dist/'
await copy(pdf + 'build/pdf.worker.min.mjs', 'pdf.worker.min.mjs')
await copy(pdf + 'build/pdf.min.mjs', 'pdf.min.mjs')
for (const path of ['wasm', 'standard_fonts', 'cmaps'])
  await cp(pdf + path, out + '/' + path, { recursive: true })
await copy('node_modules/tesseract.js/dist/worker.min.js', 'ocr.js')
await copy('node_modules/tesseract.js-core/tesseract-core-lstm.wasm.js', 'ocr-core.js')
await copy('node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz', 'eng.traineddata.gz')
let notices = ''
for (const name of [
  'react',
  'react-dom',
  'scheduler',
  'lucide-react',
  'pdfjs-dist',
  'tesseract.js',
  'tesseract.js-core',
]) {
  notices +=
    '\n' +
    name +
    '\n' +
    (await readFile('node_modules/' + name + '/LICENSE' + (name === 'tesseract.js' ? '.md' : ''), 'utf8'))
}
await writeFile(out + '/notices.txt', notices)
const options = {
  entryPoints: ['main.jsx'],
  outdir: out,
  bundle: true,
  splitting: true,
  format: 'esm',
  target: 'es2022',
  jsx: 'automatic',
  minify: true,
  legalComments: 'eof',
  define: { 'process.env.NODE_ENV': '"production"' },
}
options.external = ['/assets/*']
if (process.argv.includes('--watch')) await (await context(options)).watch()
else {
  await build(options)
  let html = await readFile('index.html', 'utf8')
  for (const file of ['main.js', 'main.css']) {
    const hash = createHash('sha256')
      .update(await readFile(out + '/' + file))
      .digest('hex')
      .slice(0, 12)
    html = html.replace('/assets/' + file, '/assets/' + file + '?v=' + hash)
  }
  await writeFile('dist/index.html', html)
}
