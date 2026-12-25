export const id = () => crypto.randomUUID()
export const date = () => new Date().toISOString()
export const money = (n) =>
  Number(n).toLocaleString('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
    minimumFractionDigits: Number(n) % 1 ? 2 : 0,
  })
export const paise = (v) => Math.round(Number(v) * 100)
export const total = (rows) => rows.reduce((s, r) => s + paise(r.amount), 0) / 100
export const categories = ['Room and care', 'Medicines', 'Tests and procedures', 'Consultation', 'Other']
export const hindi = {
  'Room and care': 'कमरा और देखभाल',
  Medicines: 'दवाइयाँ',
  'Tests and procedures': 'जाँच और उपचार',
  Consultation: 'परामर्श',
  Other: 'अन्य',
  cashless: 'कैशलेस',
  reimbursement: 'प्रतिपूर्ति',
  draft: 'मसौदा',
  preparing: 'तैयारी',
  submitted: 'जमा किया',
  completed: 'पूरा',
  closed: 'बंद',
  'Policy copy': 'पॉलिसी की प्रति',
  'Hospital bill': 'अस्पताल का बिल',
  'Discharge summary': 'डिस्चार्ज सारांश',
  Prescriptions: 'पर्चे',
  'Investigation reports': 'जाँच रिपोर्ट',
  'Payment receipts': 'रसीदें',
  'Claim form': 'दावा फ़ॉर्म',
  'Preauthorisation form': 'पूर्व अनुमति फ़ॉर्म',
  'Pharmacy bills': 'दवा के बिल',
}
export function category(line) {
  return (
    categories[
      [
        /room|nursing|icu|bed|कमरा/i,
        /medicine|pharma|drug|tablet|दवा/i,
        /test|surgery|scan|x-ray|lab|procedure|जाँच/i,
        /doctor|consult|visit|परामर्श/i,
      ].findIndex((rule) => rule.test(line))
    ] || 'Other'
  )
}
export const blank = () => ({ description: '', amount: '', category: 'Other' })
export function extract(pages) {
  const rows = []
  let stated = null
  pages.forEach((text, i) => {
    for (const raw of text.split(/\r?\n/)) {
      const match = raw
        .trim()
        .match(/^(.+?)(?:\s*[|,;:\t]\s*|\s+)(?:(?:INR|Rs\.?|₹)\s*)?([0-9][0-9,]*(?:\.\d{1,2})?)\s*$/i)
      if (!match) continue
      const name = match[1].trim().replace(/\s*[|:]+$/, '')
      const amount = Number(match[2].replaceAll(',', ''))
      if (!name || amount > 9999999999 || !/[\p{L}]/u.test(name)) continue
      if (/^(grand total|bill total|total(?: amount)?|net payable|net amount|कुल)$/i.test(name)) {
        stated = amount
        continue
      }
      if (
        /^(?:(?:invoice|bill|receipt|policy)(?:\s*(?:no\.?|number|id))?|uhid|date|contact|phone|balance|due|amount paid|paid|discount|subtotal|sub total|total|age|page|mobile)\b/i.test(
          name,
        )
      )
        continue
      if (rows.length >= 500) throw Error('long')
      rows.push({
        description: name.slice(0, 180),
        amount: String(amount),
        page: i + 1,
        category: category(name),
      })
    }
  })
  return { rows, stated }
}
export function duplicates(rows) {
  const seen = new Set(),
    flags = new Set()
  for (const [i, r] of rows.entries()) {
    const key = r.description.trim().replace(/\s+/g, ' ').toLowerCase() + '|' + paise(r.amount)
    if (r.description && seen.has(key)) flags.add(i)
    seen.add(key)
  }
  return flags
}
export function documentFrom(title, kind, pages, fingerprint) {
  return {
    title,
    kind,
    pages,
    fingerprint,
    id: id(),
    created: date(),
    ...(kind === 'bill' ? extract(pages) : {}),
  }
}
const concepts = [
  ['room', 'rent', 'कमरा', 'कमरे', 'किराया', 'किराए', 'bed'],
  ['copay', 'copayment', 'co-payment', 'सह', 'भुगतान'],
  ['exclusions', 'excluded', 'बहिष्करण', 'अपवर्जन', 'excluded', 'consumables', 'disposable'],
  ['claim', 'reports', 'receipt', 'documents', 'दस्तावेज़', 'दावे', 'बिल', 'prescription'],
  ['waiting', 'प्रतीक्षा', 'अवधि'],
  ['deductible', 'कटौती'],
  ['pharmacy', 'medicine', 'medicines', 'दवा'],
  ['surgery', 'procedure', 'procedures', 'operation'],
]
const tokens = (text) =>
  text
    .toLowerCase()
    .match(/[\p{L}\p{M}0-9-]+/gu)
    ?.filter(
      (w) =>
        w.length > 2 &&
        ![
          'what',
          'does',
          'the',
          'are',
          'and',
          'this',
          'that',
          'about',
          'policy',
          'say',
          'मेरी',
          'क्या',
          'में',
          'पॉलिसी',
          'लिए',
          'है',
          'बारे',
          'लिखा',
        ].includes(w),
    ) || []
export function findEvidence(query, policies) {
  const terms = new Set(tokens(query)),
    synonyms = new Set(concepts.filter((g) => g.some((w) => terms.has(w))).flat())
  return policies
    .flatMap((p) =>
      p.pages.flatMap((page, i) =>
        page
          .split(/\n+|(?<=[.!?।])\s+/u)
          .flatMap((line) => line.match(/.{1,550}/gu) || [])
          .map((text) => {
            const words = new Set(tokens(text))
            const score = [...words].reduce((n, w) => n + (terms.has(w) ? 4 : synonyms.has(w) ? 1 : 0), 0)
            return { title: p.title, page: i + 1, text, score }
          }),
      ),
    )
    .filter((s) => s.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, 4)
}
export function checklist(kind, bill, policy) {
  const rows = [
    'Policy copy',
    'Hospital bill',
    'Discharge summary',
    'Prescriptions',
    'Investigation reports',
    'Claim form',
    ...(kind === 'cashless' ? ['Preauthorisation form'] : ['Payment receipts', 'Pharmacy bills']),
  ]
  return {
    id: id(),
    created_at: date(),
    claim_type: kind,
    status: 'draft',
    bill_id: bill?.id,
    policy_id: policy?.id,
    notes: '',
    items: rows.map((label) => {
      const page = policy?.pages.findIndex((text) =>
        text.toLowerCase().includes(label.toLowerCase().replace(/s$/, '')),
      )
      return { id: id(), label, completed: false, page: page >= 0 ? page + 1 : null }
    }),
  }
}
export function toAccountData(raw) {
  return {
    documents: raw.documents.map((d) => {
      const review = raw.reviews.find((r) => r.document_id === d.id)
      const doc = documentFrom(d.title, d.kind, [d.text.replace(/^\[PAGE 1\]\s*/, '')])
      return {
        ...doc,
        id: d.id,
        created: d.created_at,
        rows: review?.result.items || doc.rows,
        reviewId: review?.id,
        reviewed: !!review?.result.reviewed_by_user,
      }
    }),
    claims: raw.claims,
    members: [],
    messages: [],
    reviews: raw.reviews,
    chats: raw.chats,
  }
}
