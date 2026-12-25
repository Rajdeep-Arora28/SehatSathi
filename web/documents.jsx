import { useEffect, useState, useRef } from 'react'
import {
  ArrowRight,
  CheckCircle2,
  Trash2,
  FileText,
  UploadCloud,
  Plus,
  Printer,
  Download,
  ArrowUpRight,
  ChevronDown,
  Wallet,
  ShieldCheck,
  ClipboardList,
  Search,
  TriangleAlert,
} from 'lucide-react'
import { useApp, Actions, Title, Empty, Sources, useLabel } from './shared'
import { api, download } from './storage'
import {
  documentFrom,
  extract,
  category,
  categories,
  blank,
  duplicates,
  total,
  money,
  findEvidence,
  date,
} from './finance'

export const titleOf = (d) =>
  d?.title === 'sample_bill.txt'
    ? 'Example Hospital · Sample bill'
    : d?.title === 'sample_policy.txt'
      ? 'Sample Family Health Plan'
      : d?.title
const readable = (v) =>
  new Date(v).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
export function Overview() {
  const { data, t, go, account, sample } = useApp()
  const label = useLabel()
  const [member, select] = useState('')
  const docs = data.documents.filter((d) => !member || member === d.member)
  const bills = docs.filter((d) => d.kind === 'bill'),
    reviewed = bills.filter((d) => d.reviewed),
    rows = reviewed.flatMap((d) => d.rows)
  const sum = total(rows),
    policies = docs.length - bills.length,
    active = data.claims.filter(
      (c) => !['closed', 'completed'].includes(c.status) && (!member || docs.some((d) => d.id === c.bill_id)),
    )
  const stats = [
    [Wallet, t('Reviewed expenses', 'समीक्षित खर्च'), money(sum), 'bills'],
    [FileText, t('Hospital bills', 'अस्पताल के बिल'), bills.length, 'bills'],
    [ShieldCheck, t('Policies', 'पॉलिसियाँ'), policies, 'policy'],
    [ClipboardList, t('Open claims', 'सक्रिय दावे'), active.length, 'claims'],
  ]
  const parts = categories
    .map((cat, i) => ({ cat, i, amount: total(rows.filter((r) => r.category === cat)) }))
    .filter((x) => x.amount > 0)
  let at = 0
  const fills = parts
    .map((p) => {
      const start = at
      at += (p.amount / sum) * 100
      return 'var(--c' + p.i + ') ' + start + '% ' + at + '%'
    })
    .join(',')
  return (
    <>
      <section className="dashboardHead">
        <h1>
          {sample
            ? t('Sample workspace', 'उदाहरण रिकॉर्ड')
            : account
              ? t('Hello, ', 'नमस्ते, ') + account.owner
              : t('Your workspace', 'आपके रिकॉर्ड')}
        </h1>
        <p>{t('Bills, policies and claims at a glance.', 'बिल, पॉलिसी और दावे एक नज़र में।')}</p>
        <button className="primary" onClick={() => go('bills')}>
          {t('Review a bill', 'बिल जाँचें')} <ArrowRight size={17} />
        </button>
      </section>
      {data.members.length > 0 && (
        <select
          className="member"
          aria-label="Family"
          value={member}
          onChange={(e) => select(e.target.value)}
        >
          <option value="">{t('All family members', 'सभी सदस्य')}</option>
          {data.members.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
      )}
      <div className="stats">
        {stats.map(([Icon, name, val, target], i) => (
          <button className={'panel stat tone' + i} key={target + i} onClick={() => go(target)}>
            <Icon />
            <small>{name}</small>
            <strong>{val}</strong>
          </button>
        ))}
      </div>
      {!docs.length ? (
        <Actions compact />
      ) : (
        <div className="pair">
          <section className="panel">
            <h2>{t('Where your money went', 'खर्च का विवरण')}</h2>
            {sum > 0 ? (
              <div className="breakdown">
                <div className="ring" style={{ background: 'conic-gradient(' + fills + ')' }}>
                  <span>
                    {reviewed.length}
                    <small>{t('Reviewed', 'समीक्षित')}</small>
                  </span>
                </div>
                <div>
                  {parts.map((p) => (
                    <div className="row part" key={p.i}>
                      <span>
                        <i style={{ background: 'var(--c' + p.i + ')' }} />
                        {label(p.cat)}
                      </span>
                      <b>{money(p.amount)}</b>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <Empty>
                <p>
                  {t('Save a bill review to see your expense breakdown.', 'खर्च देखने के लिए बिल समीक्षा सहेजें।')}
                </p>
                <button className="link" onClick={() => go('bills')}>
                  {t('Open bills', 'बिल खोलें')} →
                </button>
              </Empty>
            )}
          </section>
          <section className="panel">
            <h2>{t('Next steps', 'अगले कदम')}</h2>
            {[
              [
                !bills.length || reviewed.length < bills.length,
                'bills',
                t('Review outstanding bills', 'बाकी बिल जाँचें'),
              ],
              [!policies, 'policy', t('Add an insurance policy', 'पॉलिसी जोड़ें')],
              [!!policies && !!reviewed.length, 'compare', t('Check policy wording', 'पॉलिसी की शर्तें देखें')],
              [
                true,
                'claims',
                active.length
                  ? t('Continue your checklist', 'सूची पूरी करें')
                  : t('Start a claim checklist', 'दावे की सूची बनाएँ'),
              ],
              [true, 'ask', t('Ask about your documents', 'दस्तावेज़ों के बारे में पूछें')],
            ]
              .filter(([yes]) => yes)
              .map(([, key, name]) => (
                <button className="row item" key={key} onClick={() => go(key)}>
                  {name}
                  <ArrowUpRight size={17} />
                </button>
              ))}
          </section>
        </div>
      )}
      {docs.length > 0 && (
        <section className="panel">
          <h2>{t('Recent documents', 'हाल के दस्तावेज़')}</h2>
          {docs.slice(0, 6).map((d) => (
            <button
              className="row item"
              key={d.id}
              onClick={() => {
                sessionStorage.setItem('selected-' + d.kind, d.id)
                go(d.kind === 'bill' ? 'bills' : 'policy')
              }}
            >
              <FileText size={18} />
              <span className="grow">{titleOf(d)}</span>
              <small>{readable(d.created)}</small>
              <ArrowRight size={17} />
            </button>
          ))}
        </section>
      )}
    </>
  )
}

function Importer({ kind, onAdd }) {
  const { run, t, setBusy, notify, data } = useApp()
  const input = useRef(null)
  const [drag, setDrag] = useState(false),
    [manual, setManual] = useState(false)
  const bill = kind === 'bill'
  const begin = (files) =>
    run(
      async () => {
        const file = files[0]
        if (!file) return
        if (files.length > 1) return notify(t('Choose one file at a time.', 'एक बार में एक फ़ाइल चुनें।'), true)
        let doc
        try {
          const { readDocument } = await import('./reader')
          const { pages, fingerprint } = await readDocument(file, (stage, i, n) =>
            setBusy(
              (stage === 'scan' ? t('Reading scan ', 'स्कैन पढ़ रहे हैं ') : t('Reading page ', 'पृष्ठ पढ़ रहे हैं ')) +
                i +
                (n !== undefined ? (stage === 'scan' ? ' · ' + n + '%' : ' / ' + n) : ''),
            ),
          )
          if (data.documents.some((d) => d.kind === kind && d.fingerprint === fingerprint))
            return notify(t('This document is already in your list.', 'यह दस्तावेज़ पहले से है।'), true)
          doc = documentFrom(file.name, kind, pages, fingerprint)
        } catch (e) {
          return notify(
            {
              size: t('Choose a file under 8 MB.', '8 MB से छोटी फ़ाइल चुनें।'),
              pages: t('Split the PDF into 30 pages or fewer.', 'PDF को 30 या कम पृष्ठों में बाँटें।'),
              long: t('Split this long document into smaller parts.', 'फ़ाइल को छोटे हिस्सों में बाँटें।'),
              pixels: t('Choose a photo below 24 megapixels.', '24 मेगापिक्सेल से छोटी फ़ोटो चुनें।'),
            }[e.message] ||
              t(
                'Could not read this file. Try an unlocked PDF, a clearer photo or manual entry.',
                'फ़ाइल पढ़ नहीं पाए। खुली PDF, साफ़ फ़ोटो या मैन्युअल एंट्री आज़माएँ।',
              ),
            true,
          )
        }
        await onAdd(doc)
      },
      t('Reading on this device…', 'डिवाइस पर पढ़ रहे हैं…'),
    )
  return (
    <div className="panel upload noprint">
      <input
        type="file"
        ref={input}
        hidden
        accept=".pdf,.jpg,.jpeg,.png,.txt,.md,.csv"
        onChange={(e) => {
          begin([...e.target.files])
          e.target.value = ''
        }}
      />
      <button
        className={'drop ' + (drag ? 'drag' : '')}
        onDragOver={(e) => {
          e.preventDefault()
          setDrag(true)
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDrag(false)
          begin([...e.dataTransfer.files])
        }}
        onClick={() => input.current.click()}
      >
        <UploadCloud size={29} />
        <strong>
          {bill ? t('Choose a hospital bill', 'अस्पताल का बिल चुनें') : t('Choose a policy', 'पॉलिसी चुनें')}
        </strong>
        <small>
          {t(
            'Drop a PDF, photo or text file here · 8 MB max · 30 pages',
            'PDF, फ़ोटो या टेक्स्ट फ़ाइल डालें · 8 MB · 30 पृष्ठ',
          )}
        </small>
      </button>
      <div className="row">
        <small>
          {t(
            'English OCR for scans. Only extracted text and edits are kept.',
            'अंग्रेज़ी स्कैन समर्थित हैं। केवल निकाला टेक्स्ट और बदलाव रखे जाते हैं।',
          )}
        </small>
        <button className="link" onClick={() => setManual(!manual)}>
          {manual ? t('Cancel', 'रद्द करें') : t('Enter manually', 'खुद दर्ज करें')}
        </button>
      </div>
      {manual && (
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault()
            const f = new FormData(e.target)
            run(async () => {
              await onAdd(documentFrom(f.get('title'), kind, [f.get('text')]))
              setManual(false)
            })
          }}
        >
          <label>
            {t('Document name', 'दस्तावेज़ का नाम')}
            <input name="title" maxLength={100} required />
          </label>
          <label>
            {bill ? t('Bill lines, one per row', 'हर पंक्ति पर एक शुल्क') : t('Policy wording', 'पॉलिसी का टेक्स्ट')}
            <textarea
              name="text"
              maxLength={100000}
              required={!bill}
              placeholder={bill ? 'Room charge | 2500\nConsultation | 800' : ''}
            />
          </label>
          <button className="primary">{t('Add document', 'दस्तावेज़ जोड़ें')}</button>
        </form>
      )}
    </div>
  )
}

export function Documents() {
  const {
    page,
    data,
    t,
    sample,
    online,
    persist,
    run,
    refresh,
    go,
    confirmLeave,
    dirty,
    notify,
    changeWorkspace,
  } = useApp()
  const bill = page === 'bills',
    kind = bill ? 'bill' : 'policy',
    docs = data.documents.filter((d) => d.kind === kind)
  const [selected, setSelected] = useState(sessionStorage.getItem('selected-' + kind)),
    [adding, add] = useState(!docs.length)
  const doc = docs.find((d) => d.id === selected) || docs[0]
  function pick(id) {
    setSelected(id)
    sessionStorage.setItem('selected-' + kind, id)
    add(false)
    dirty.current = false
  }
  async function create(record) {
    await persist(
      { ...data, documents: [record, ...data.documents] },
      t('Document added. Check the extracted details.', 'दस्तावेज़ जुड़ा। विवरण जाँचें।'),
    )
    pick(record.id)
  }
  function remove() {
    if (confirm(t('Delete this document and its saved review?', 'दस्तावेज़ और समीक्षा हटाएँ?')))
      run(async () => {
        if (online) {
          await api('/web/examples/' + doc.id, undefined, 'DELETE')
          await refresh()
        } else
          await persist({
            ...data,
            documents: data.documents.filter((d) => d.id !== doc.id),
            messages: [],
            claims: data.claims.map((c) => ({
              ...c,
              [kind + '_id']: c[kind + '_id'] === doc.id ? null : c[kind + '_id'],
            })),
          })
        pick('')
      })
  }
  return (
    <>
      <Title
        sub={
          bill
            ? t('Check every charge against your original bill.', 'हर शुल्क मूल बिल से मिलाएँ।')
            : t('Find the words that matter in your insurance policy.', 'अपनी पॉलिसी की ज़रूरी शर्तें खोजें।')
        }
        action={
          sample ? (
            <button className="subtle" onClick={changeWorkspace}>
              {t('Use my files', 'अपनी फ़ाइलें चुनें')}
            </button>
          ) : (
            docs.length > 0 && (
              <button
                className="primary"
                onClick={() => {
                  if (confirmLeave()) {
                    dirty.current = false
                    add(!adding)
                  }
                }}
              >
                {adding ? (
                  t('Cancel', 'रद्द करें')
                ) : (
                  <>
                    <Plus size={17} />
                    {bill ? t('Add bill', 'बिल जोड़ें') : t('Add policy', 'पॉलिसी जोड़ें')}
                  </>
                )}
              </button>
            )
          )
        }
      >
        {bill ? t('Bill review', 'बिल की जाँच') : t('Your policies', 'आपकी पॉलिसियाँ')}
      </Title>
      {!sample && (adding || !docs.length) ? (
        <Importer kind={kind} onAdd={create} />
      ) : !doc ? (
        <Empty>
          {t('No sample document here. Open the sample again to restore it.', 'उदाहरण फिर से खोलें।')}
        </Empty>
      ) : (
        <>
          <div className="row docpicker noprint">
            <select
              aria-label="Document"
              value={doc.id}
              onChange={(e) => {
                if (confirmLeave()) pick(e.target.value)
              }}
            >
              {docs.map((d) => (
                <option key={d.id} value={d.id}>
                  {titleOf(d)}
                </option>
              ))}
            </select>
            {data.members.length > 0 && (
              <select
                aria-label="Family member"
                value={doc.member || ''}
                onChange={(e) => {
                  const member = e.target.value
                  run(() =>
                    persist({
                      ...data,
                      documents: data.documents.map((d) => (d.id === doc.id ? { ...d, member } : d)),
                    }),
                  )
                }}
              >
                <option value="">{t('Choose member', 'सदस्य चुनें')}</option>
                {data.members.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))}
              </select>
            )}
            <button className="icon danger" title={t('Remove document', 'दस्तावेज़ हटाएँ')} onClick={remove}>
              <Trash2 size={18} />
            </button>
          </div>
          {bill ? <Bill key={doc.id} doc={doc} /> : <Policy key={doc.id} doc={doc} />}
        </>
      )}
    </>
  )
}
function Policy({ doc }) {
  const { go, t } = useApp()
  const [q, query] = useState('')
  const sources = findEvidence(q, [doc])
  return (
    <section className="panel stack">
      <div className="row">
        <h2>{titleOf(doc)}</h2>
        <button className="subtle" onClick={() => go('compare')}>
          {t('Compare with bill', 'बिल से मिलाएँ')}
          <ArrowRight size={17} />
        </button>
      </div>
      <label>
        {t('Search this policy', 'पॉलिसी खोजें')}
        <input type="search" value={q} onChange={(e) => query(e.target.value)} />
      </label>
      <div className="flex wraprow">
        {[
          ['Room rent', 'कमरे का किराया'],
          ['Waiting period', 'प्रतीक्षा अवधि'],
          ['Exclusions', 'अपवर्जन'],
          ['Co-payment', 'सह भुगतान'],
          ['Claim documents', 'दस्तावेज़'],
        ].map(([a, b]) => (
          <button className="tag" key={a} onClick={() => query(t(a, b))}>
            {t(a, b)}
          </button>
        ))}
      </div>
      {q &&
        (!sources.length ? (
          <p>{t('No matching text. Check the original policy.', 'कोई मिलान नहीं मिला। मूल पॉलिसी देखें।')}</p>
        ) : (
          <Sources list={sources} />
        ))}
      <Original doc={doc} expanded={!q} />
    </section>
  )
}
function Original({ doc, expanded = false }) {
  const { t } = useApp()
  return (
    <details className="original" open={expanded}>
      <summary>
        {t('Extracted text', 'निकाला गया टेक्स्ट')}
        <ChevronDown size={17} />
      </summary>
      {doc.pages.map((text, i) => (
        <div key={i}>
          <b>
            {t('Page ', 'पृष्ठ ')}
            {i + 1}
          </b>
          <pre>{text}</pre>
        </div>
      ))}
    </details>
  )
}
function Bill({ doc }) {
  const { data, t, go, dirty, persist, online, sample, run, notify } = useApp()
  const [rows, setRows] = useState(doc.rows.length ? doc.rows : [blank()]),
    [edited, setEdited] = useState(false)
  const label = useLabel(),
    flags = duplicates(rows),
    sum = total(rows),
    change = (arr) => {
      dirty.current = true
      setEdited(true)
      setRows(arr)
    }
  const update = (i, values) => change(rows.map((r, n) => (n === i ? { ...r, ...values } : r)))
  const exportRows = () =>
    download('SehatSathi-bill.csv', [
      [titleOf(doc)],
      ['Item', 'Amount INR', 'Category', 'Check'],
      ...rows.map((r, i) => [r.description, r.amount, r.category, flags.has(i) ? 'Check repeat' : '']),
      ['Total', sum],
    ])
  const save = (e) => {
    e.preventDefault()
    run(async () => {
      if (rows.some((r) => !r.description.trim() || r.amount === '' || !Number.isFinite(+r.amount)))
        return notify(t('Complete all lines.', 'सभी पंक्तियाँ भरें।'), true)
      let reviewId = doc.reviewId
      if (online) {
        const analysis = await api('/web/review/' + doc.id, {})
        reviewId = analysis.analysis_id
        await api(
          '/web/review/' + reviewId,
          {
            items: rows.map((r) => ({
              description: r.description,
              amount: r.amount,
              category: r.category,
              review_required: r.category === 'Other' || flags.has(rows.indexOf(r)),
            })),
          },
          'PUT',
        )
      }
      const updated = { ...doc, rows, reviewId, reviewed: true, reviewedAt: date() }
      await persist(
        { ...data, documents: data.documents.map((d) => (d.id === doc.id ? updated : d)) },
        t('Review saved', 'समीक्षा सहेजी गई'),
      )
      setEdited(false)
    })
  }
  return (
    <form className="panel stack" onSubmit={save}>
      <div className="row">
        <div>
          <small>
            {doc.reviewed && !edited
              ? t('Reviewed total', 'समीक्षित जोड़')
              : t('Line item total', 'मदों का जोड़')}
          </small>
          <h2 className="amount">{money(sum)}</h2>
        </div>
        <div className="flex noprint">
          <button type="button" className="subtle" onClick={exportRows}>
            <Download size={16} /> CSV
          </button>
          <button type="button" className="subtle" onClick={() => window.print()}>
            <Printer size={16} /> PDF
          </button>
        </div>
      </div>
      <div className="printOnly">
        {titleOf(doc)}
        {rows.map((r, i) => (
          <div key={i} className="printRow">
            <span>
              {r.description} {flags.has(i) ? t('(check repeat)', '(दोहराव जाँचें)') : ''}
            </span>
            <span>{label(r.category)}</span>
            <span>{money(r.amount)}</span>
          </div>
        ))}
      </div>
      {doc.stated !== null && doc.stated !== undefined && (
        <div className={Math.abs(doc.stated - sum) > 0.004 ? 'warn' : 'ok'}>
          {t('Printed total', 'बिल का कुल')} {money(doc.stated)} ·{' '}
          {Math.abs(doc.stated - sum) > 0.004
            ? t('Check the difference of ', 'अंतर जाँचें ') + money(Math.abs(doc.stated - sum))
            : t('Matches the line items', 'पंक्तियों से मेल खाता है')}
        </div>
      )}
      {!!flags.size && (
        <div className="warn">
          <TriangleAlert size={17} />{' '}
          {t(
            'Possible duplicate charge. Check dates and quantities before removing a line.',
            'दोहराया गया शुल्क हो सकता है। हटाने से पहले दिनांक और मात्रा जाँचें।',
          )}
        </div>
      )}
      {!doc.rows.length && (
        <p>
          {t(
            'No clear charges found. Enter each line from the original bill.',
            'शुल्क नहीं मिले। मूल बिल से मदें दर्ज करें।',
          )}
        </p>
      )}
      <Original doc={doc} />
      <div className="linegrid labels">
        <small>{t('Charge', 'शुल्क')}</small>
        <small>{t('Category', 'श्रेणी')}</small>
        <small>{t('Amount (₹)', 'राशि (₹)')}</small>
      </div>
      {rows.map((r, i) => (
        <div key={i} className={'linegrid ' + (flags.has(i) ? 'flag' : '')}>
          <input
            required
            readOnly={sample}
            aria-label={'Charge ' + (i + 1)}
            maxLength={180}
            value={r.description}
            onChange={(e) => update(i, { description: e.target.value, category: category(e.target.value) })}
          />
          <select
            aria-label={'Category ' + (i + 1)}
            disabled={sample}
            value={r.category}
            onChange={(e) => update(i, { category: e.target.value })}
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {label(c)}
              </option>
            ))}
          </select>
          <input
            required
            aria-label={'Amount ' + (i + 1)}
            value={r.amount}
            type="number"
            step=".01"
            min="0"
            max="9999999999"
            onChange={(e) => update(i, { amount: e.target.value })}
          />
          <button
            type="button"
            className="icon danger noprint"
            aria-label={'Remove ' + (i + 1)}
            disabled={rows.length === 1}
            onClick={() => change(rows.filter((_, n) => n !== i))}
          >
            <XIcon />
          </button>
          {flags.has(i) && <small className="repeat">{t('Check repeat', 'दोहराव जाँचें')}</small>}
        </div>
      ))}
      {!sample && rows.length < 500 && (
        <button className="link noprint" type="button" onClick={() => change([...rows, blank()])}>
          <Plus size={17} />
          {t('Add charge', 'शुल्क जोड़ें')}
        </button>
      )}
      <div className="row noprint">
        {doc.reviewed && !edited ? (
          <>
            <span className="saved">
              <CheckCircle2 size={18} />
              {t('Review saved', 'समीक्षा सहेजी गई')}
            </span>
            <button type="button" className="primary" onClick={() => go('compare')}>
              {t('Compare with policy', 'पॉलिसी से मिलाएँ')} <ArrowRight size={17} />
            </button>
          </>
        ) : (
          <button className="primary">
            {t('Save review', 'समीक्षा सहेजें')}
            <CheckCircle2 size={17} />
          </button>
        )}
      </div>
    </form>
  )
}
function XIcon() {
  return <Trash2 size={16} />
}

export function Compare() {
  const { t, go, data, run, online } = useApp()
  const bills = data.documents.filter((d) => d.kind === 'bill' && d.reviewed),
    policies = data.documents.filter((d) => d.kind === 'policy')
  const [bid, setBill] = useState(sessionStorage.getItem('selected-bill')),
    [pid, setPolicy] = useState(sessionStorage.getItem('selected-policy')),
    [result, show] = useState(null)
  const bill = bills.find((d) => d.id === bid) || bills[0],
    policy = policies.find((d) => d.id === pid) || policies[0]
  const compare = () =>
    run(async () => {
      const value = online
        ? await api('/api/comparison', { bill_id: bill.id, policy_id: policy.id })
        : {
            total: total(bill.rows),
            items: bill.rows.map((r) => ({ ...r, evidence: findEvidence(r.description, [policy]) })),
          }
      show(value)
    })
  return (
    <>
      <Title
        sub={t(
          'Find policy passages related to each reviewed charge.',
          'हर समीक्षित मद से जुड़ी पॉलिसी की शर्त खोजें।',
        )}
      >
        {t('Bill and policy', 'बिल और पॉलिसी')}
      </Title>
      {!bill || !policy ? (
        <Empty>
          <p>
            {!bill
              ? t('Save a bill review to start.', 'पहले बिल की समीक्षा सहेजें।')
              : t('Add a policy to compare.', 'तुलना के लिए पॉलिसी जोड़ें।')}
          </p>
          <button className="primary" onClick={() => go(!bill ? 'bills' : 'policy')}>
            {!bill ? t('Review bill', 'बिल जाँचें') : t('Add policy', 'पॉलिसी जोड़ें')} →
          </button>
        </Empty>
      ) : (
        <>
          <section className="panel stack noprint">
            <div className="pair">
              {[
                [bills, bill, setBill, t('Reviewed bill', 'समीक्षित बिल')],
                [policies, policy, setPolicy, t('Policy', 'पॉलिसी')],
              ].map(([list, d, set, name]) => (
                <label key={name}>
                  {name}
                  <select
                    value={d.id}
                    onChange={(e) => {
                      show(null)
                      set(e.target.value)
                      sessionStorage.setItem('selected-' + d.kind, e.target.value)
                    }}
                  >
                    {list.map((item) => (
                      <option key={item.id} value={item.id}>
                        {titleOf(item)}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <button className="primary" onClick={compare}>
              <Search size={18} />
              {t('Compare documents', 'तुलना करें')}
            </button>
          </section>
          {result && (
            <section className="panel stack">
              <div className="row">
                <h2>{money(result.total)}</h2>
                <button className="subtle noprint" onClick={() => window.print()}>
                  <Printer size={17} /> PDF
                </button>
              </div>
              <p>
                {t(
                  'These passages are search matches. Ask your insurer which conditions apply.',
                  'ये खोज के परिणाम हैं। लागू शर्तों की पुष्टि बीमा कंपनी से करें।',
                )}
              </p>
              {result.items.map((r, i) => (
                <details key={i} open={i === 0}>
                  <summary>
                    {r.description} · {money(r.amount)}
                    <ChevronDown size={18} />
                  </summary>
                  {r.evidence.length ? (
                    <Sources list={r.evidence} />
                  ) : (
                    <p>
                      {t(
                        'No matching clause found. Check the policy schedule.',
                        'संबंधित अंश नहीं मिला। पॉलिसी देखें।',
                      )}
                    </p>
                  )}
                </details>
              ))}
              <button className="primary noprint" onClick={() => go('claims')}>
                {t('Prepare a claim', 'दावा तैयार करें')} →
              </button>
            </section>
          )}
        </>
      )}
    </>
  )
}
