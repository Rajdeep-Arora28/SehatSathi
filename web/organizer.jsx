import { useState, useEffect } from 'react'
import {
  Plus,
  Trash2,
  Download,
  Printer,
  ArrowRight,
  Send,
  UserRound,
  LogOut,
  CheckCircle2,
  MessagesSquare,
} from 'lucide-react'
import { empty, api, download } from './storage'
import { checklist, id, date, findEvidence, total, money, duplicates } from './finance'
import { useApp, useLabel, Empty, Sources, Title } from './shared'
import { titleOf } from './documents'

export function Claims() {
  const { t, data, run, persist, online, refresh, notify } = useApp()
  const [adding, setAdding] = useState(!data.claims.length),
    [selected, choose] = useState('')
  const label = useLabel(),
    current = data.claims.find((c) => c.id === selected) || data.claims[0]
  const create = (e) => {
    e.preventDefault()
    const fields = Object.fromEntries(new FormData(e.target))
    run(async () => {
      let claim
      if (online) {
        claim = await api('/api/claims', {
          claim_type: fields.type,
          bill_id: fields.bill || null,
          policy_id: fields.policy || null,
        })
        await refresh()
      } else {
        claim = checklist(
          fields.type,
          ...['bill', 'policy'].map((key) => data.documents.find((d) => d.id === fields[key])),
        )
        await persist({ ...data, claims: [claim, ...data.claims] })
      }
      choose(claim.id)
      setAdding(false)
      notify(t('Checklist created', 'सूची बनाई गई'))
    })
  }
  const remove = () => {
    if (confirm(t('Delete this checklist?', 'सूची हटाएँ?')))
      run(async () => {
        if (online) {
          await api('/api/claims/' + current.id, undefined, 'DELETE')
          await refresh()
        } else
          await persist({ ...data, claims: data.claims.filter((c) => c.id !== current.id), messages: [] })
        choose('')
        setAdding(data.claims.length === 1)
      })
  }
  return (
    <>
      <Title
        sub={t(
          'Track the paperwork you need to take to the hospital or insurer.',
          'अस्पताल या बीमा कंपनी के लिए कागज़ तैयार रखें।',
        )}
        action={
          current && (
            <button className="primary" onClick={() => setAdding(!adding)}>
              {adding ? (
                t('Cancel', 'रद्द करें')
              ) : (
                <>
                  <Plus size={17} />
                  {t('New claim', 'नया दावा')}
                </>
              )}
            </button>
          )
        }
      >
        {t('Claim preparation', 'दावे की तैयारी')}
      </Title>
      {adding ? (
        <form className="panel stack" onSubmit={create}>
          <h2>{t('New checklist', 'नई सूची')}</h2>
          <label>
            {t('Claim type', 'दावे का प्रकार')}
            <select name="type">
              {['reimbursement', 'cashless'].map((k) => (
                <option key={k} value={k}>
                  {label(k)}
                </option>
              ))}
            </select>
          </label>
          <div className="pair">
            {['bill', 'policy'].map((kind) => {
              const choices = data.documents.filter((d) => d.kind === kind)
              const preferred = sessionStorage.getItem('selected-' + kind)
              return (
                <label key={kind}>
                  {kind === 'bill' ? t('Bill', 'बिल') : t('Policy', 'पॉलिसी')}
                  <select
                    name={kind}
                    defaultValue={choices.some((d) => d.id === preferred) ? preferred : choices[0]?.id || ''}
                  >
                    <option value="">{t('No linked document', 'दस्तावेज़ के बिना')}</option>
                    {choices.map((d) => (
                      <option key={d.id} value={d.id}>
                        {titleOf(d)}
                      </option>
                    ))}
                  </select>
                </label>
              )
            })}
          </div>
          <button className="primary">
            {t('Create checklist', 'सूची बनाएँ')}
            <ArrowRight size={17} />
          </button>
        </form>
      ) : (
        current && (
          <>
            <div className="row noprint">
              <select aria-label="Choose claim" value={current.id} onChange={(e) => choose(e.target.value)}>
                {data.claims.map((c, i) => (
                  <option key={c.id} value={c.id}>
                    {label(c.claim_type)} · {label(c.status)} · #{data.claims.length - i}
                  </option>
                ))}
              </select>
              <button className="icon danger" aria-label="Delete claim" onClick={remove}>
                <Trash2 size={18} />
              </button>
            </div>
            <Checklist key={current.id} claim={current} />
          </>
        )
      )}
    </>
  )
}
function Checklist({ claim }) {
  const { data, t, online, persist, run, sample } = useApp()
  const [notes, setNotes] = useState(claim.notes)
  const label = useLabel()
  const done = claim.items.filter((i) => i.completed).length
  const save = (patch) =>
    run(async () => {
      let updated = { ...claim, ...patch, notes }
      if (online)
        updated = await api(
          '/api/claims/' + claim.id,
          { status: updated.status, items: updated.items.map(({ id, completed }) => ({ id, completed })) },
          'PUT',
        )
      await persist(
        { ...data, claims: data.claims.map((c) => (c.id === claim.id ? updated : c)) },
        t('Checklist saved', 'सूची सहेजी गई'),
      )
    })
  return (
    <section className="panel stack">
      <div className="row">
        <h2>
          {label(claim.claim_type)} · {done}/{claim.items.length}
        </h2>
        <div className="flex noprint">
          <button
            className="subtle"
            onClick={() =>
              download('SehatSathi-claim.csv', [
                [claim.claim_type, claim.status],
                ['Notes', notes],
                ['Document', 'Ready', 'Policy mention'],
                ...claim.items.map((i) => [i.label, i.completed, i.source || i.page || '']),
              ])
            }
          >
            <Download size={16} /> CSV
          </button>
          <button className="subtle" onClick={() => window.print()}>
            <Printer size={16} /> PDF
          </button>
        </div>
      </div>
      <progress value={done} max={claim.items.length} />
      <div className="flex wraprow">
        {data.documents
          .filter((d) => [claim.bill_id, claim.policy_id].includes(d.id))
          .map((d) => (
            <span className="tag" key={d.id}>
              {titleOf(d)}
            </span>
          ))}
      </div>
      <label>
        {t('Your recorded status', 'आपके अनुसार स्थिति')}
        <select value={claim.status} onChange={(e) => save({ status: e.target.value })}>
          {['draft', 'preparing', 'submitted', 'completed', 'closed'].map((s) => (
            <option key={s} value={s}>
              {label(s)}
            </option>
          ))}
        </select>
      </label>
      <small>
        {t(
          'Tick only documents you have. This checklist is for preparation. Confirm requirements and submit through your insurer.',
          'केवल उपलब्ध दस्तावेज़ चुनें। शर्तें जाँचें और दावा बीमा कंपनी के पास जमा करें।',
        )}
      </small>
      <div>
        {claim.items.map((item) => {
          const page = item.page || item.source?.match(/page (\d+)/)?.[1]
          return (
            <label key={item.id} className={'item flex ' + (item.completed ? 'checked' : '')}>
              <input
                type="checkbox"
                checked={item.completed}
                onChange={() =>
                  save({
                    items: claim.items.map((i) => (i.id === item.id ? { ...i, completed: !i.completed } : i)),
                  })
                }
              />
              <span className="grow">{label(item.label)}</span>
              <small>{page ? t('Mentioned on page ', 'पृष्ठ ') + page : t('Suggested', 'सुझाव')}</small>
            </label>
          )
        })}
      </div>
      {!sample && (
        <>
          <label>
            {t('Notes', 'नोट्स')}
            <textarea value={notes} maxLength={2000} onChange={(e) => setNotes(e.target.value)} />
          </label>
          <button className="subtle noprint" disabled={notes === claim.notes} onClick={() => save({ notes })}>
            {t('Save notes', 'नोट्स सहेजें')}
          </button>
        </>
      )}
    </section>
  )
}

export function Assistant() {
  const { data, t, hi, persist, online, run, refresh } = useApp()
  const [text, setText] = useState(''),
    [cid, pick] = useState(''),
    [thread, show] = useState([])
  const [presets, setPresets] = useState({})
  const prompts = online
    ? Object.values(presets).map((p) => p[hi ? 1 : 0])
    : [
        t('Explain my hospital bill.', 'मेरा अस्पताल का बिल समझाएं।'),
        t('What does my policy say about room rent?', 'मेरी पॉलिसी में कमरे के किराए के बारे में क्या लिखा है?'),
        t('Which claim documents are missing?', 'दावे के कौन से दस्तावेज़ बाकी हैं?'),
      ]
  useEffect(() => {
    if (online) run(async () => setPresets((await api('/api/assistant/config')).sample_questions))
  }, [])
  const messages = online ? thread : data.messages
  const bill = data.documents.find((d) => d.kind === 'bill'),
    policies = data.documents.filter((d) => d.kind === 'policy'),
    claim = data.claims[0]
  function ask(question) {
    run(async () => {
      if (online) {
        const answer = await api('/api/assistant/ask', {
          question,
          language: hi ? 'Hindi' : 'English',
          bill_id: /bill|बिल/i.test(question) ? bill?.id : null,
          policy_ids: policies.map((d) => d.id),
          conversation_id: cid || null,
        })
        pick(answer.conversation_id)
        show((await api('/api/assistant/conversations/' + answer.conversation_id)).messages)
        await refresh()
      } else {
        let sources = findEvidence(question, policies)
        let answer = sources.length
          ? t(
              'I found these matching passages. Confirm the terms with your insurer.',
              'ये अंश मिले। शर्तों की पुष्टि बीमा कंपनी से करें।',
            )
          : t(
              'I couldn’t find matching wording. Add a document or try a more specific term.',
              'मिलान नहीं मिला। दस्तावेज़ जोड़ें या दूसरा शब्द आज़माएँ।',
            )
        if (/missing|checklist|बाकी/i.test(question)) {
          const items = claim?.items.filter((i) => !i.completed)
          answer = claim
            ? t('Remaining items', 'बाकी दस्तावेज़') + ' · ' + (items.map((i) => i.label).join(', ') || '0')
            : t('Create a claim checklist first.', 'पहले दावे की सूची बनाएँ।')
          sources = []
        } else if (/bill|charge|खर्च|बिल/i.test(question) && bill) {
          answer =
            titleOf(bill) +
            ' · ' +
            money(total(bill.rows)) +
            ' · ' +
            duplicates(bill.rows).size +
            t(' potential repeats. Check the original.', ' संभावित दोहराव। मूल बिल देखें।')
          sources = bill.rows.map((r) => ({
            title: bill.title,
            text: r.description + ' · ' + money(r.amount),
            page: r.page,
          }))
        }
        await persist({
          ...data,
          messages: [
            ...data.messages,
            { role: 'user', content: question },
            { role: 'assistant', content: answer, metadata: { sources } },
          ].slice(-40),
        })
      }
      setText('')
    })
  }
  return (
    <>
      <Title
        sub={t(
          'Search your policy text or check the latest bill and claim. Answers use document matches.',
          'पॉलिसी खोजें या ताज़ा बिल और दावा जाँचें। जवाब दस्तावेज़ों से आते हैं।',
        )}
      >
        {t('Ask Sathi', 'साथी से पूछें')}
      </Title>
      {online && (
        <select
          aria-label="Conversation"
          value={cid}
          onChange={(e) => {
            const value = e.target.value
            run(async () => {
              pick(value)
              show(value ? (await api('/api/assistant/conversations/' + value)).messages : [])
            })
          }}
        >
          <option value="">{t('New conversation', 'नई बातचीत')}</option>
          {data.chats.map((chat, i) => (
            <option key={chat.id} value={chat.id}>
              #{data.chats.length - i} · {new Date(chat.created_at).toLocaleDateString()}
            </option>
          ))}
        </select>
      )}
      <div className="panel stack">
        {!messages.length && (
          <Empty>
            <MessagesSquare />
            <p>{t('Choose a question to get started.', 'शुरू करने के लिए सवाल चुनें।')}</p>
          </Empty>
        )}
        {messages.map((m, i) => (
          <article key={i} className={'bubble ' + m.role}>
            {m.content}
            <Sources list={m.metadata?.sources} />
          </article>
        ))}
        <div className="flex wraprow">
          {prompts.map((q) => (
            <button className="tag" key={q} onClick={() => ask(q)}>
              {q}
            </button>
          ))}
        </div>
        {!online && (
          <form
            className="flex"
            onSubmit={(e) => {
              e.preventDefault()
              ask(text.trim())
            }}
          >
            <input
              aria-label="Question"
              required
              minLength={3}
              maxLength={500}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t('Search your documents…', 'दस्तावेज़ खोजें…')}
            />
            <button className="primary" disabled={text.trim().length < 3} aria-label="Ask">
              <Send size={18} />
            </button>
          </form>
        )}
        {!!messages.length && (
          <button
            className="link danger"
            onClick={() => {
              if (confirm(t('Delete conversation?', 'बातचीत हटाएँ?')))
                run(async () => {
                  if (online) {
                    await api('/api/assistant/conversations/' + cid, undefined, 'DELETE')
                    show([])
                    pick('')
                    await refresh()
                  } else await persist({ ...data, messages: [] })
                })
            }}
          >
            {t('Delete conversation', 'बातचीत हटाएँ')}
          </button>
        )}
      </div>
    </>
  )
}

export function Settings() {
  const { data, account, t, sample, online, run, persist, auth, exit, notify, changeWorkspace } = useApp()
  return (
    <>
      <Title>{t('Settings', 'सेटिंग्स')}</Title>
      <section className="panel stack">
        <h2>{account ? account.owner : t('This tab', 'यह टैब')}</h2>
        <p>
          {t(
            'Personal files are read on this device. Signed-in reviews use encrypted browser storage. They cannot be recovered after clearing this browser. Signed-in sample records are saved online.',
            'निजी फ़ाइलें डिवाइस पर पढ़ी जाती हैं। साइन इन पर समीक्षा इसी ब्राउज़र में एन्क्रिप्ट होती है। ब्राउज़र डेटा हटाने पर वापस नहीं मिलेगी। उदाहरण ऑनलाइन रहते हैं।',
          )}
        </p>
        <div className="flex wraprow">
          <button className="subtle" onClick={changeWorkspace}>
            {sample ? t('My workspace', 'मेरे रिकॉर्ड') : t('Open sample workspace', 'उदाहरण खोलें')}
          </button>
          {account ? (
            <button className="subtle" onClick={() => exit()}>
              <LogOut size={16} />
              {t('Sign out', 'साइन आउट')}
            </button>
          ) : (
            <button className="primary" onClick={() => auth('login')}>
              {t('Sign in', 'साइन इन')}
            </button>
          )}
        </div>
      </section>
      {!sample && (
        <section className="panel stack">
          <h2>{t('Family members', 'परिवार के सदस्य')}</h2>
          <p>{t('Use a nickname to group documents and expenses.', 'दस्तावेज़ और खर्चों के लिए उपनाम रखें।')}</p>
          {data.members.map((m) => (
            <div className="item row" key={m.id}>
              <UserRound size={17} />
              <b className="grow">{m.name}</b>
              <button
                className="icon danger"
                aria-label="Remove member"
                onClick={() => {
                  if (confirm(t('Remove this member? Their documents will stay.', 'सदस्य हटाएँ? दस्तावेज़ रहेंगे।')))
                    run(() =>
                      persist({
                        ...data,
                        members: data.members.filter((x) => x.id !== m.id),
                        documents: data.documents.map((d) =>
                          d.member === m.id ? { ...d, member: null } : d,
                        ),
                      }),
                    )
                }}
              >
                <Trash2 size={17} />
              </button>
            </div>
          ))}
          <form
            className="flex"
            onSubmit={(e) => {
              e.preventDefault()
              const form = e.target
              const name = form.elements.nickname.value.trim()
              if (name)
                run(async () => {
                  await persist({ ...data, members: [...data.members, { id: id(), name }] })
                  form.reset()
                })
            }}
          >
            <input
              required
              name="nickname"
              maxLength={35}
              aria-label="Nickname"
              placeholder={t('Nickname', 'उपनाम')}
            />
            <button className="primary">
              <Plus size={16} />
              {t('Add', 'जोड़ें')}
            </button>
          </form>
        </section>
      )}
      {online && (
        <div className="panel">
          <h2>{t('Saved reports', 'सहेजी गई रिपोर्ट')}</h2>
          {!data.reviews.length && <p>{t('No reports yet.', 'कोई रिपोर्ट नहीं।')}</p>}
          {data.reviews.map((r) => (
            <div className="item row" key={r.id}>
              {money(r.result.total)} · {new Date(r.created_at).toLocaleDateString()}{' '}
              <span className="flex">
                {['pdf', 'csv'].map((ext) => (
                  <a className="link" key={ext} href={'/web/review/' + r.id + '/report.' + ext}>
                    {ext.toUpperCase()}
                  </a>
                ))}
              </span>
            </div>
          ))}
        </div>
      )}
      {account && (
        <form
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault()
            const body = Object.fromEntries(new FormData(e.target))
            run(async () => {
              await api('/api/account/password/change', body)
              sessionStorage.clear()
              location.replace('/')
            })
          }}
        >
          <h2>{t('Change password', 'पासवर्ड बदलें')}</h2>
          <label>
            {t('Current password', 'वर्तमान पासवर्ड')}
            <input name="current_password" type="password" required autoComplete="current-password" />
          </label>
          <label>
            {t('New password · 10 or more characters', 'नया पासवर्ड · कम से कम 10 अक्षर')}
            <input
              name="password"
              type="password"
              required
              minLength={10}
              maxLength={200}
              autoComplete="new-password"
            />
          </label>
          <button className="subtle">{t('Update and sign out', 'बदलें और साइन आउट करें')}</button>
        </form>
      )}
      <div className="panel flex wraprow">
        {!sample && (
          <button
            className="link danger"
            onClick={() => {
              if (
                confirm(
                  t(
                    'Erase all personal reviews, claims, members and messages from this workspace?',
                    'सभी निजी रिकॉर्ड हटाएँ?',
                  ),
                )
              )
                run(() => persist(empty(), t('Cleared', 'हटाया गया')))
            }}
          >
            {t('Clear personal records', 'निजी रिकॉर्ड हटाएँ')}
          </button>
        )}
        {account && (
          <button
            className="link danger"
            onClick={() => {
              if (
                prompt(
                  t(
                    'To permanently delete your account, type your username.',
                    'खाता स्थायी रूप से हटाने के लिए अपना नाम लिखें।',
                  ),
                ) === account.owner
              )
                exit(true)
            }}
          >
            {t('Delete account', 'खाता हटाएँ')}
          </button>
        )}
      </div>
    </>
  )
}
