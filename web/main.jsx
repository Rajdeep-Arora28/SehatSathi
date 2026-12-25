import { useEffect, useState, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight,
  LogOut,
  Menu,
  X,
  LockKeyhole,
  FlaskConical,
  CheckCircle,
  AlertCircle,
  LoaderCircle,
} from 'lucide-react'
import { api, openStorage, empty } from './storage'
import { toAccountData } from './finance'
import { AppContext, Brand, Lang, Modal, nav, useApp } from './shared'
import Landing from './landing'
import { Overview, Documents, Compare } from './documents'
import { Claims, Assistant, Settings } from './organizer'
import './style.css'

function SignIn({ mode, close, login }) {
  const { auth, t } = useApp()
  const [error, setError] = useState(''),
    [waiting, setWaiting] = useState(false)
  const register = mode === 'register'
  async function submit(e) {
    e.preventDefault()
    setWaiting(true)
    setError('')
    try {
      const account = await api('/web/auth/' + mode, Object.fromEntries(new FormData(e.target)))
      await login(account, register)
    } catch (e) {
      setError(
        {
          409: t('This username is taken. Try another one.', 'यह नाम पहले से है।'),
          401: t('Check your username and password.', 'नाम और पासवर्ड जाँचें।'),
          429: t('Too many attempts. Try again in a few minutes.', 'कुछ मिनट बाद फिर कोशिश करें।'),
        }[e.status] ||
          t(
            'Could not open your workspace. Reload and check browser storage.',
            'ब्राउज़र का स्टोरेज जाँचें और पेज फिर खोलें।',
          ),
      )
    } finally {
      setWaiting(false)
    }
  }
  return (
    <Modal
      close={close}
      title={register ? t('Create your account', 'खाता बनाएँ') : t('Welcome back', 'फिर से स्वागत है')}
    >
      <p>
        {t(
          'Save your reviews in this browser. Choose a username without personal or health details.',
          'समीक्षाएँ इसी ब्राउज़र में सहेजें। नाम में निजी या स्वास्थ्य जानकारी न डालें।',
        )}
      </p>
      <form onSubmit={submit} className="stack">
        <label>
          {t('Username', 'उपयोगकर्ता नाम')}
          <input
            name="username"
            autoComplete="username"
            autoFocus
            required
            pattern="[a-zA-Z0-9_.\-]{3,40}"
            maxLength={40}
          />
          <small>
            {t(
              '3–40 letters, numbers, dots, dashes or underscores',
              '3–40 अंग्रेज़ी अक्षर, अंक, बिंदु, डैश या अंडरस्कोर',
            )}
          </small>
        </label>
        <label>
          {t('Password', 'पासवर्ड')}
          <input
            name="password"
            autoComplete={register ? 'new-password' : 'current-password'}
            type="password"
            required
            minLength={10}
            maxLength={200}
          />
          <small>{t('At least 10 characters', 'कम से कम 10 अक्षर')}</small>
        </label>
        {error && (
          <div role="alert" className="warn">
            {error}
          </div>
        )}
        <button className="primary" disabled={waiting}>
          {register ? t('Create account', 'खाता बनाएँ') : t('Sign in', 'साइन इन')}
          <ArrowRight size={18} />
        </button>
        <button type="button" className="link" onClick={() => auth(register ? 'login' : 'register')}>
          {register
            ? t('Already registered? Sign in', 'पहले से खाता है? साइन इन करें')
            : t('New here? Create account', 'नए हैं? खाता बनाएँ')}
        </button>
      </form>
    </Modal>
  )
}

function Workspace() {
  const { page, go, account, auth, t, exit, sample, changeWorkspace, busy, confirmLeave } = useApp()
  const [open, setOpen] = useState(false)
  const Screen = {
    home: Overview,
    bills: Documents,
    policy: Documents,
    compare: Compare,
    ask: Assistant,
    claims: Claims,
    settings: Settings,
  }[page]
  return (
    <div className="workspace">
      <div className="mobilebar row">
        <Brand />
        <button className="icon" aria-label="Menu" onClick={() => setOpen(!open)}>
          {open ? <X /> : <Menu />}
        </button>
      </div>
      {open && <button className="shade" aria-label="Close menu" onClick={() => setOpen(false)} />}
      <aside className={open ? 'show' : ''}>
        <Brand />
        <nav>
          {nav.map(([key, Icon, en, hi]) => (
            <button
              key={key}
              aria-current={page === key ? 'page' : undefined}
              onClick={() => {
                go(key)
                setOpen(false)
              }}
            >
              <Icon size={19} />
              {t(en, hi)}
            </button>
          ))}
        </nav>
        <div className="aside-bottom">
          <button
            className="switch"
            onClick={() => {
              changeWorkspace()
              setOpen(false)
            }}
          >
            {sample ? <LockKeyhole /> : <FlaskConical />}
            {sample ? t('My documents', 'मेरे दस्तावेज़') : t('Sample workspace', 'उदाहरण देखें')}
          </button>
          <div className="row">
            <Lang />
            {account ? (
              <button
                className="icon"
                title={t('Sign out', 'साइन आउट')}
                aria-label="Sign out"
                onClick={() => confirmLeave() && exit()}
              >
                <LogOut size={19} />
              </button>
            ) : (
              <button className="link" onClick={() => auth('login')}>
                {t('Sign in', 'साइन इन')}
              </button>
            )}
          </div>
        </div>
      </aside>
      <main className="desk">
        <div className="row context">
          <span>
            {sample ? <FlaskConical size={16} /> : <LockKeyhole size={16} />}
            {sample
              ? t('Sample records', 'उदाहरण रिकॉर्ड')
              : account
                ? t('Encrypted on this browser', 'इस ब्राउज़र में एन्क्रिप्टेड')
                : t('Kept in this tab', 'इस टैब में सहेजा')}
          </span>
          {account ? (
            <button className="user" onClick={() => go('settings')}>
              <b>{account.owner[0]}</b>
              {account.owner}
            </button>
          ) : (
            <button className="link" onClick={() => auth('register')}>
              {t('Create account', 'खाता बनाएँ')}
              <ArrowRight size={15} />
            </button>
          )}
        </div>
        {sample && (
          <div className="tip row">
            {t(
              'These records are fictional. Your own files stay separate.',
              'ये काल्पनिक रिकॉर्ड हैं। आपकी फ़ाइलें अलग रहती हैं।',
            )}
            <button className="link" onClick={changeWorkspace}>
              {t('Use my files', 'अपनी फ़ाइलें चुनें')} →
            </button>
          </div>
        )}
        <Screen key={page + sample + (account?.device_namespace || '')} />
        <div className="fineprint">
          {t(
            'Check extracted details against the original. Confirm coverage and claim requirements with your insurer.',
            'सभी विवरण मूल दस्तावेज़ से मिलाएँ। कवरेज और दावे की ज़रूरतें बीमा कंपनी से जाँचें।',
          )}
        </div>
      </main>
    </div>
  )
}

function App() {
  const [hi, setHi] = useState(localStorage.getItem('language') === 'Hindi')
  const t = (en, hindi) => (hi ? hindi : en)
  const [page, setPage] = useState('landing'),
    [mode, auth] = useState(null),
    [account, setAccount] = useState(null)
  const [unavailable, setUnavailable] = useState(false)
  const pending = useRef('home')
  const [device, setDevice] = useState(empty),
    [example, setExample] = useState(empty),
    [sample, setSample] = useState(false)
  const [busy, setBusy] = useState(''),
    [message, setMessage] = useState(null),
    [ready, setReady] = useState(false)
  const storage = useRef(),
    dirty = useRef(false),
    timeout = useRef(),
    running = useRef(false)
  const data = sample ? example : device
  const confirmLeave = () => !dirty.current || confirm(t('Discard unsaved changes?', 'बिना सहेजे बदलाव हटाएँ?'))
  function notify(text, error = false) {
    setMessage({ text, error })
    clearTimeout(timeout.current)
    timeout.current = setTimeout(() => setMessage(null), error ? 8000 : 3500)
  }
  function requestAccount(destination = 'home') {
    if (unavailable) {
      notify(t('Sign-in is unavailable. Reload to retry.', 'साइन इन उपलब्ध नहीं है। फिर कोशिश करें।'), true)
      return
    }
    pending.current = destination
    auth('login')
  }
  function go(key, force = false) {
    if (!account && key !== 'landing') return requestAccount(key)
    navigate(key, force)
  }
  function navigate(key, force = false) {
    if (!force && !confirmLeave()) return
    dirty.current = false
    if (key === 'landing') setSample(false)
    setPage(key)
    sessionStorage.setItem('view', key)
    history.replaceState(null, '', location.pathname)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  async function run(fn, caption = t('Working…', 'काम जारी है…')) {
    if (running.current) return
    running.current = true
    setBusy(caption)
    try {
      return await fn()
    } catch (e) {
      if (e.status === 401) {
        lockWorkspace()
        notify(t('Your session ended. Sign in to continue.', 'सत्र समाप्त हुआ। फिर साइन इन करें।'), true)
        auth('login')
      } else
        notify(
          e.userMessage ||
            (e.message === 'conflict'
              ? t(
                  'This workspace changed in another tab. Reload before saving.',
                  'दूसरे टैब में बदलाव हुए। फिर खोलें।',
                )
              : e.name === 'QuotaExceededError'
                ? t('Browser storage is full. Export your work and free up space.', 'ब्राउज़र में जगह खाली करें।')
                : t('That action failed. Check your connection and try again.', 'कनेक्शन जाँचकर फिर कोशिश करें।')),
          true,
        )
    } finally {
      setBusy('')
      running.current = false
    }
  }
  async function persist(next, success) {
    if (sample) {
      setExample(next)
    } else {
      await storage.current.save(next)
      setDevice(next)
    }
    dirty.current = false
    if (success) notify(success)
  }
  async function refresh() {
    const val = toAccountData(await api('/web/history'))
    setExample(val)
    return val
  }
  async function loadExample() {
    await api('/web/examples', {})
    await refresh()
    setSample(true)
  }
  function changeWorkspace() {
    if (!confirmLeave()) return
    if (sample) {
      setSample(false)
      go('home', true)
    } else
      run(async () => {
        await loadExample()
        go('home', true)
      })
  }
  async function login(user, register = false, initial = false) {
    if (!user) {
      lockWorkspace()
      setReady(true)
      return
    }
    const vault = await openStorage(user)
    if (user && !initial) {
      const guest = JSON.parse(sessionStorage.getItem('private-tab') || 'null')
      if (
        guest &&
        (guest.documents.length || guest.claims.length || guest.members.length || guest.messages.length) &&
        confirm(
          t(
            'Save this tab’s personal records to this account on this browser?',
            'इस टैब के रिकॉर्ड इस ब्राउज़र में खाते के साथ सहेजें?',
          ),
        )
      ) {
        for (const key of Object.keys(empty())) vault.records[key] = [...guest[key], ...vault.records[key]]
        await vault.save(vault.records)
        sessionStorage.removeItem('private-tab')
      }
      if (register && hi) await api('/api/preferences', { language: 'Hindi' }, 'PUT')
    }
    if (user && !register) setHi(user.language === 'Hindi')
    storage.current = vault
    setDevice(vault.records)
    setAccount(user)
    setSample(false)
    setExample(empty())
    auth(null)
    const last = sessionStorage.getItem('view')
    if (!initial) {
      const next = pending.current
      pending.current = 'home'
      navigate(next === 'sample' ? 'home' : next, true)
      if (next === 'sample') await openSample()
    } else if (last && nav.some(([key]) => key === last) && !location.hash) {
      if (sessionStorage.getItem('wasSample') === 'yes') {
        await refresh()
        setSample(true)
      }
      setPage(last)
    } else if (last !== 'landing' && !location.hash) setPage('home')
    setReady(true)
  }
  function lockWorkspace() {
    dirty.current = false
    storage.current = null
    setAccount(null)
    setDevice(empty())
    setExample(empty())
    setSample(false)
    setPage('landing')
    setMessage(null)
    for (const name of ['sample-tab', 'view', 'wasSample']) sessionStorage.removeItem(name)
  }
  const exit = (erase = false) =>
    run(async () => {
      if (erase) {
        await api('/web/account', undefined, 'DELETE')
        await storage.current.erase()
      } else await api('/web/logout', {})
      lockWorkspace()
      localStorage.setItem('signed-out', String(Date.now()))
      location.replace('/')
    })
  useEffect(() => {
    api('/web/session')
      .catch((error) => {
        if (error.status !== 503) throw error
        setUnavailable(true)
        return null
      })
      .then((user) => login(user, false, true))
      .catch(() => {
        setReady('failed')
      })
    function check(e) {
      if (dirty.current) {
        e.preventDefault()
        e.returnValue = true
      }
    }
    addEventListener('beforeunload', check)
    return () => removeEventListener('beforeunload', check)
  }, [])
  useEffect(() => {
    document.documentElement.lang = hi ? 'hi' : 'en-IN'
    localStorage.setItem('language', hi ? 'Hindi' : 'English')
  }, [hi])
  useEffect(() => {
    if (ready) sessionStorage.setItem('wasSample', sample ? 'yes' : 'no')
  }, [sample, ready])
  useEffect(() => {
    if (!ready || !account) return
    const verify = async () => {
      if (document.hidden) return
      try {
        const user = await api('/web/session')
        if (user?.device_namespace !== account.device_namespace) lockWorkspace()
      } catch {
        lockWorkspace()
        setUnavailable(true)
      }
    }
    const signedOut = (event) => {
      if (event.key === 'signed-out') lockWorkspace()
    }
    window.addEventListener('storage', signedOut)
    window.addEventListener('pageshow', verify)
    const timer = setInterval(verify, 60000)
    document.addEventListener('visibilitychange', verify)
    return () => {
      clearInterval(timer)
      window.removeEventListener('storage', signedOut)
      window.removeEventListener('pageshow', verify)
      document.removeEventListener('visibilitychange', verify)
    }
  }, [account, ready])
  const toggle = () =>
    run(async () => {
      if (account) await api('/api/preferences', { language: hi ? 'English' : 'Hindi' }, 'PUT')
      setHi(!hi)
    })
  const explore = () => (account ? openSample() : requestAccount('sample'))
  const openSample = () =>
    run(async () => {
      await loadExample()
      navigate('bills', true)
    })
  const value = {
    page,
    go,
    account,
    t,
    hi,
    toggle,
    auth: (key) => {
      if (unavailable) {
        notify(
          t(
            'Accounts are temporarily unavailable. Reload to retry.',
            'खाता सेवा अस्थायी रूप से बंद है। पेज फिर खोलें।',
          ),
          true,
        )
        return
      }
      if (confirmLeave()) auth(key)
    },
    exit,
    dirty,
    confirmLeave,
    notify,
    run,
    busy,
    setBusy,
    data,
    device,
    persist,
    sample,
    online: !!account && sample,
    changeWorkspace,
    explore,
    refresh,
  }
  if (ready === 'failed')
    return (
      <main className="wrap stack">
        <h1>{t('Unable to open your workspace', 'वर्कस्पेस नहीं खुला')}</h1>
        <p role="alert">
          {t(
            'Check your connection and allow site storage, then try again.',
            'कनेक्शन और ब्राउज़र स्टोरेज जाँचें, फिर कोशिश करें।',
          )}
        </p>
        <button className="primary" onClick={() => location.reload()}>
          {t('Try again', 'फिर कोशिश करें')}
        </button>
      </main>
    )
  return (
    <AppContext.Provider value={value}>
      {unavailable && (
        <div className="warn outage" role="status">
          {t(
            'Sign-in is temporarily unavailable. Your workspace is locked.',
            'साइन इन अभी उपलब्ध नहीं है। आपका वर्कस्पेस लॉक है।',
          )}
          <button className="link" onClick={() => location.reload()}>
            {t('Retry', 'फिर कोशिश करें')}
          </button>
        </div>
      )}
      {!ready || !account || page === 'landing' ? <Landing /> : <Workspace />}
      {mode && (
        <SignIn
          key={mode}
          mode={mode}
          login={login}
          close={() => {
            pending.current = 'home'
            auth(null)
          }}
        />
      )}
      {(!ready || busy) && (
        <div className="loading" role="status">
          <span>
            <LoaderCircle className="spin" size={20} />
            {busy || t('Opening SehatSathi…', 'खुल रहा है…')}
          </span>
        </div>
      )}
      {message && (
        <button
          role="alert"
          className={'toast ' + (message.error ? 'error' : '')}
          onClick={() => setMessage(null)}
        >
          {message.error ? <AlertCircle /> : <CheckCircle />}
          {message.text}
          <X size={16} />
        </button>
      )}
    </AppContext.Provider>
  )
}
createRoot(document.getElementById('root')).render(<App />)
