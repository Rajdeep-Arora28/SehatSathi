import { useState } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  Play,
  LockKeyhole,
  Plus,
  Menu,
  X,
  ShieldCheck,
  ScanLine,
  FileCheck2,
  FolderHeart,
} from 'lucide-react'
import { useApp, Actions, Brand, Lang } from './shared'
export default function Landing() {
  const { t, go, account, auth, explore, device } = useApp()
  const [menu, setMenu] = useState(false)
  const start = () => go('bills')
  const nav = [
    ['tools', 'Tools', 'साधन'],
    ['how', 'How it works', 'कैसे काम करता है'],
    ['privacy', 'Privacy', 'गोपनीयता'],
    ['faq', 'FAQs', 'सवाल'],
  ]
  const faq = [
    [
      'Can I start without an account?',
      'क्या मैं खाते के बिना शुरू कर सकता हूँ?',
      'Yes. Work in this tab or explore a separate sample. Download your review before closing the tab, or sign in to save it on this browser.',
      'हाँ। इसी टैब में काम करें या अलग उदाहरण देखें। टैब बंद करने से पहले समीक्षा डाउनलोड करें या इसी ब्राउज़र में सहेजने के लिए साइन इन करें।',
    ],
    [
      'Which documents can I use?',
      'कौन से दस्तावेज़ इस्तेमाल कर सकते हैं?',
      'Add a PDF of up to 30 pages, JPG, PNG or text document up to 8 MB. Scans use English text recognition. You can correct the extracted lines and enter missing charges.',
      '30 पृष्ठ तक की PDF, JPG, PNG या टेक्स्ट फ़ाइल जोड़ें। सीमा 8 MB है। स्कैन में अंग्रेज़ी अक्षर पहचाने जाते हैं। आप पंक्तियाँ सुधार और जोड़ सकते हैं।',
    ],
    [
      'How does SehatSathi use my information?',
      'मेरी जानकारी कहाँ रहती है?',
      'Your personal files and extracted text stay in your browser. Signed-in reviews are encrypted on this device using a key provided by your account. Account details, language and signed-in sample activity are stored on the server. Clearing browser storage removes your device records.',
      'निजी फ़ाइल और उनका टेक्स्ट ब्राउज़र में रहता है। साइन इन पर समीक्षा इसी डिवाइस पर एन्क्रिप्ट होती है। खाता, भाषा और उदाहरण का काम सर्वर पर रहता है। ब्राउज़र डेटा हटाने पर स्थानीय रिकॉर्ड मिटेंगे।',
    ],
    [
      'Does this submit my claim?',
      'क्या इससे मेरा दावा जमा होगा?',
      'SehatSathi helps you prepare a checklist and review policy wording. Contact your insurer or hospital to confirm coverage and submit the claim.',
      'साथी सूची बनाने और पॉलिसी पढ़ने में मदद करता है। कवरेज की पुष्टि और दावा जमा करने के लिए बीमा कंपनी या अस्पताल से संपर्क करें।',
    ],
  ]
  return (
    <div className="landing">
      <header className="mast">
        <div className="wrap row">
          <Brand />
          <nav className={menu ? 'open' : ''}>
            {nav.map(([href, en, hi]) => (
              <a key={href} href={'#' + href} onClick={() => setMenu(false)}>
                {t(en, hi)}
              </a>
            ))}
            {menu && (
              <button
                className="link"
                onClick={() =>
                  account || device.documents.length || device.claims.length ? go('home') : auth('register')
                }
              >
                {account || device.documents.length || device.claims.length
                  ? t('My workspace', 'मेरे रिकॉर्ड')
                  : t('Create account', 'खाता बनाएँ')}{' '}
                <ArrowRight size={16} />
              </button>
            )}
          </nav>
          <div className="flex">
            <Lang />
            {!account && (
              <button className="text login" onClick={() => auth('login')}>
                {t('Sign in', 'साइन इन')}
              </button>
            )}
            <button
              className="primary topcta"
              onClick={() =>
                account || device.documents.length || device.claims.length ? go('home') : auth('register')
              }
            >
              {account || device.documents.length || device.claims.length
                ? t('My workspace', 'मेरे रिकॉर्ड')
                : t('Get started', 'शुरू करें')}{' '}
              <ArrowUpRight size={17} />
            </button>
            <button
              className="icon burger"
              aria-label="Menu"
              aria-expanded={menu}
              onClick={() => setMenu(!menu)}
            >
              {menu ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="wrap">
            <h1>
              {t('Hospital bills,', 'अस्पताल के बिल,')}
              <br />
              <em>{t('made clearer.', 'अब आसान।')}</em>
            </h1>
            <p>
              {t(
                'Check your charges, understand your insurance and get your claim ready. All in one place.',
                'अपने खर्च जाँचें, बीमा समझें और दावे की तैयारी एक ही जगह करें।',
              )}
            </p>
            <div className="hero-actions">
              <button className="primary" onClick={start}>
                {t('Review my bill', 'मेरा बिल जाँचें')}
                <ArrowRight size={20} />
              </button>
              <button className="preview" onClick={explore}>
                <span>
                  <Play size={12} fill="currentColor" />
                </span>
                {t('Try a sample', 'उदाहरण देखें')}
              </button>
            </div>
            <div className="confidential">
              <LockKeyhole size={15} />
              {t('Your files stay on this device', 'आपकी फ़ाइलें इसी डिवाइस पर रहती हैं')}
            </div>
          </div>
        </section>
        <section id="tools" className="wrap section">
          <h2>{t('What would you like to do?', 'आप क्या करना चाहेंगे?')}</h2>
          <Actions />
        </section>
        <section id="how" className="wrap explainer">
          <div>
            <span className="eyebrow">{t('How it works', 'कैसे काम करता है')}</span>
            <h2>
              {t('From hospital desk', 'अस्पताल से लेकर')}
              <br />
              <em>{t('to claim checklist.', 'दावे की तैयारी तक।')}</em>
            </h2>
            <button className="subtle" onClick={explore}>
              {t('Walk through an example', 'उदाहरण देखें')} <ArrowRight size={17} />
            </button>
          </div>
          <div>
            {[
              [
                ScanLine,
                'Read your bill',
                'बिल पढ़ें',
                'Choose a file or enter charges yourself. Check each line against the original.',
                'फ़ाइल चुनें या शुल्क भरें। हर पंक्ति मूल बिल से मिलाएँ।',
              ],
              [
                ShieldCheck,
                'Look up the small print',
                'शर्तें समझें',
                'Match charges with the relevant wording and page numbers in your policy.',
                'खर्चों से जुड़ी पॉलिसी की शर्तें और पृष्ठ खोजें।',
              ],
              [
                FileCheck2,
                'Bring the right paperwork',
                'कागज़ तैयार करें',
                'Track receipts, reports and forms. Take a copy to your insurer.',
                'रसीदें, रिपोर्ट और फ़ॉर्म की सूची बीमा कंपनी को दिखाएँ।',
              ],
            ].map(([Icon, x, y, m, n]) => (
              <article key={x}>
                <Icon />
                <div>
                  <strong>{t(x, y)}</strong>
                  <p>{t(m, n)}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
        <section id="privacy" className="wrap privacy">
          <FolderHeart size={40} />
          <div>
            <h2>{t('Your paperwork stays with you.', 'कागज़ात आपके पास रहते हैं।')}</h2>
            <p>{t(faq[2][2], faq[2][3])}</p>
          </div>
        </section>
        <section id="faq" className="wrap faq">
          <h2>{t('Common questions', 'आम सवाल')}</h2>
          {faq.map(([x, y, m, n]) => (
            <details key={x}>
              <summary>
                {t(x, y)}
                <Plus size={20} />
              </summary>
              <p>{t(m, n)}</p>
            </details>
          ))}
        </section>
      </main>
      <footer className="wrap row">
        <Brand />
        <small>
          {t(
            'For document review and claim preparation. Your insurer decides coverage.',
            'दस्तावेज़ और दावे की तैयारी के लिए। कवरेज बीमा कंपनी तय करती है।',
          )}
        </small>
      </footer>
    </div>
  )
}
