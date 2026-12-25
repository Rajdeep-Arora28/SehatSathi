import { createContext, useContext, useRef, useEffect } from 'react'
import {
  X,
  Languages,
  ArrowRight,
  HeartPulse,
  FileText,
  ShieldCheck,
  ClipboardList,
  LayoutGrid,
  MessagesSquare,
  Settings,
  Scale,
} from 'lucide-react'
import { hindi } from './finance'
export const AppContext = createContext(null)
export const useApp = () => useContext(AppContext)
export const tools = [
  [
    'bills',
    FileText,
    'Review a bill',
    'बिल जाँचें',
    'Check amounts and spot repeated charges.',
    'राशियाँ और दोहराए गए शुल्क जाँचें।',
  ],
  [
    'policy',
    ShieldCheck,
    'Understand a policy',
    'पॉलिसी समझें',
    'Find limits, exclusions and waiting periods.',
    'सीमाएँ, अपवर्जन और प्रतीक्षा अवधि खोजें।',
  ],
  [
    'claims',
    ClipboardList,
    'Prepare a claim',
    'दावा तैयार करें',
    'Build a checklist and track what’s missing.',
    'सूची बनाकर देखिए क्या बाकी है।',
  ],
]
export const nav = [
  ['home', LayoutGrid, 'Overview', 'अवलोकन'],
  ['bills', FileText, 'Hospital bills', 'अस्पताल के बिल'],
  ['policy', ShieldCheck, 'Policies', 'पॉलिसियाँ'],
  ['compare', Scale, 'Compare', 'तुलना'],
  ['claims', ClipboardList, 'Claims', 'दावे'],
  ['ask', MessagesSquare, 'Ask Sathi', 'साथी से पूछें'],
  ['settings', Settings, 'Settings', 'सेटिंग्स'],
]
export function Brand() {
  const { go } = useApp()
  return (
    <button className="brand" onClick={() => go('landing')} aria-label="SehatSathi">
      <img src="/assets/mark.svg" alt="" />
      Sehat<span>Sathi</span>
    </button>
  )
}
export function Lang() {
  const { hi, t, toggle } = useApp()
  return (
    <button className="lang" onClick={toggle} aria-label={t('Switch to Hindi', 'Switch to English')}>
      <Languages size={18} />
      {hi ? 'English' : 'हिन्दी'}
    </button>
  )
}
export function Modal({ title, close, children }) {
  const ref = useRef(null)
  useEffect(() => {
    let node = ref.current
    node.showModal()
    return () => node.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="modal">
        <button className="icon close" aria-label="Close" onClick={close}>
          <X />
        </button>
        <h2>{title}</h2>
        {children}
      </div>
    </dialog>
  )
}
export function Actions({ compact }) {
  const { t, go } = useApp()
  return (
    <div className={'tools ' + (compact ? 'compact' : '')}>
      {tools.map(([target, Icon, en, hi, sub, subHi]) => (
        <button className={'tool ' + target} key={target} onClick={() => go(target)}>
          <span className="symbol">
            <Icon strokeWidth={1.75} />
          </span>
          <span>
            <strong>{t(en, hi)}</strong>
            <small>{t(sub, subHi)}</small>
          </span>
          <ArrowRight size={19} />
        </button>
      ))}
    </div>
  )
}
export function Empty({ children }) {
  return (
    <div className="empty">
      <HeartPulse size={26} />
      {children}
    </div>
  )
}
export function Title({ children, action, sub }) {
  return (
    <div className="row title">
      <div>
        <h1>{children}</h1>
        {sub && <p>{sub}</p>}
      </div>
      {action}
    </div>
  )
}
export function Sources({ list }) {
  const { t } = useApp()
  return list?.map((s, i) => (
    <blockquote key={i}>
      {s.text}
      <cite>
        {s.title}
        {s.page ? ' · ' + t('Page ', 'पृष्ठ ') + s.page : ''}
      </cite>
    </blockquote>
  ))
}
export function useLabel() {
  const { hi } = useApp()
  return (label) => (hi ? hindi[label] || label : label[0]?.toUpperCase() + label.slice(1))
}
