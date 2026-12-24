"""Build the project blueprint PDF from reviewed, repository-local content."""
from pathlib import Path
from shutil import copyfile
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "SehatSathi_Project_Blueprint.pdf"
W, H = A4
NAVY, TEAL, MUTED = "#102D3B", "#087E79", "#425D68"
PALE, LINE, WHITE = "#EAF5F2", "#D5E4E4", "#FFFFFF"
STYLE = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=16,
                       textColor=colors.HexColor(NAVY), alignment=TA_LEFT)

PAGES = [
    ("01 / Product", "The family workspace", "A practical path from documents to informed questions.", [
        ("Collect", "Upload synthetic bills and policies as PDF, JPG or PNG. Background processing stores the original privately and identifies labelled fields. Review uncertain values against the source."),
        ("Review", "Correct line descriptions, categories and amounts. Repeated lines and arithmetic differences are prompts to verify, not proof of an error or fraud."),
        ("Compare", "Find policy wording relevant to a reviewed bill. Examine the page references. A conditional estimate needs verified terms and explicit assumptions."),
        ("Prepare", "Create a cashless or reimbursement checklist, record progress and download a summary. The user or insurer handles submission."),
    ]),
    ("02 / Experience", "Personalisation and navigation", "A focused workspace with clear actions and source context.", [
        ("Home", "Expense totals use the latest saved review per bill. Category and review month charts reflect saved data. Claim status and reminders come from the account."),
        ("Language", "English and Hindi interface choices are saved per account. Document excerpts retain their source language. Review translations with native speakers before release."),
        ("Settings", "Manage display name, family labels and password. Email verification and recovery require a configured SMTP service. A verified policy expiry can create a renewal reminder."),
        ("Trust", "Separate bundled examples from user documents. Public hosting accepts synthetic examples only. Make source excerpts and uncertainty visible throughout the workflow."),
    ]),
    ("03 / Architecture", "One connected system", "Streamlit, FastAPI and a durable database.", [
        ("Browser to API", "The Streamlit server calls FastAPI with an account session token. The API validates inputs and checks ownership. A combined hosted container binds the API to loopback."),
        ("Storage", "SQLite supports local development; PostgreSQL supports hosted use. Versioned additive migrations create claims, jobs, policy chunks, accounts and conversations."),
        ("Workers", "A database lease assigns queued work to a worker. OCR runs in a separate process with a timeout. Failed jobs can be retried; original bytes remain account scoped."),
        ("Operations", "Readiness checks, request identifiers and process metrics support diagnosis. A single combined instance is the current deployment unit."),
    ]),
    ("04 / Intelligence", "Evidence before answers", "Local processing is the default; external AI is optional.", [
        ("Extraction", "Text PDFs use a text reader. Scanned pages and images use local RapidOCR and PDFium. Labelled fields carry source pages; absent values remain unknown."),
        ("Retrieval", "Policy chunks are indexed with sparse hashed word vectors and bilingual concept aliases. This is lexical search. Relevant excerpts can be incomplete."),
        ("Assistant", "Local mode displays evidence. A configured model can generate a structured explanation after per request consent. Citation identifiers are checked against retrieved sources."),
        ("Cost control", "External requests have a token cap and daily request limits. A failed request is not retried automatically. Provider costs and data retention require review."),
    ]),
    ("05 / Calculations", "Transparent financial checks", "Rules are explicit and results remain conditional.", [
        ("Consistency", "Compare line totals with a stated subtotal. When all values exist, check subtotal plus tax minus discount and paid plus outstanding. Missing inputs remain unknown."),
        ("Charge flags", "Exact repeated descriptions and amounts are marked for review. A line representing a large share of the same bill may prompt clarification. No market price is invented."),
        ("Policy comparison", "Link each reviewed line to matching policy text. Wording about exclusions, waiting periods or limits is not an insurer decision."),
        ("Estimate", "The user confirms eligible lines, deductible, remaining limit and calculation order. A source linked verified co-payment is required. The estimate is not a payout promise."),
    ]),
    ("06 / Privacy", "Protect the workspace", "Synthetic use is the current release boundary.", [
        ("Access", "Passwords use salted PBKDF2. Sessions are random tokens stored as hashes and expire after 12 hours. API ownership checks protect documents, claims and conversations."),
        ("Files", "Uploads have signature, size, page and pixel limits. Originals are stored privately in the database. Configure encrypted storage and backups for hosted operation."),
        ("Consent", "External AI is off by default. A user must consent before the question and selected excerpts are sent to the provider. Email recovery is optional and uses expiring codes."),
        ("Release gate", "Real patient use requires independent security and privacy review, a lawful processing basis, retention rules, malware controls, audit operations and tested recovery."),
    ]),
    ("07 / Deployment", "Deployment and cost gates", "A synthetic public service and a prepared AWS path.", [
        ("Render", "The existing free configuration uses a web service and PostgreSQL. It forces synthetic-only mode. Free resources can sleep or expire; verify the deployed revision and export important records."),
        ("AWS template", "CloudFormation describes an HTTPS load balancer, Fargate task, private RDS and scoped secret access in an existing VPC. The template has been linted locally and has not been deployed."),
        ("Bootstrap", "After approval and stack creation, run the one time database bootstrap task. Verify its exit code before setting the application task count to one and configuring DNS."),
        ("Cost and rollback", "Review regional estimates for compute, database, load balancing, secrets and transfer. Budget alerts are not spending caps. Roll back to a reviewed image and verify database compatibility."),
    ]),
    ("08 / Delivery", "Verification and handover", "Small changes, evidence and explicit release gates.", [
        ("Tests", "Run API, ownership, account recovery, OCR, retrieval, comparison and Streamlit tests. Test with generated synthetic records. Validate PostgreSQL and the target environment separately."),
        ("Review", "Check mobile and desktop layouts, keyboard navigation, OCR errors, duplicate uploads and network failures. Evaluate representative synthetic documents in both languages."),
        ("Work split", "Codex owns integration, migrations, tests and deployment configuration. Claude can review interface concepts and documentation in isolated changes. Review each change before merging."),
        ("Next gates", "Confirm live deployment revision, test cloud infrastructure with an approved budget, configure email or model services only when authorized, and complete independent security review."),
    ]),
]


def box(c, x, y, width, height, fill, radius=10):
    c.setFillColor(colors.HexColor(fill))
    c.roundRect(x, y, width, height, radius, fill=1, stroke=0)


def paragraph(c, text, x, top, width, style=STYLE):
    p = Paragraph(escape(text), style)
    _, height = p.wrap(width, H)
    p.drawOn(c, x, top - height)
    return top - height


def footer(c, page):
    c.setStrokeColor(colors.HexColor(LINE))
    c.line(42, 43, W - 42, 43)
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor(MUTED))
    c.drawString(42, 27, "SEHATSATHI  /  PROJECT BLUEPRINT")
    c.drawRightString(W - 42, 27, f"{page:02d} / {len(PAGES) + 1:02d}")


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUTPUT), pagesize=A4)
    c.setTitle("SehatSathi Project Blueprint")
    c.setAuthor("SehatSathi")
    box(c, 0, H - 360, W, 360, NAVY, 0)
    c.setFillColor(colors.HexColor("#72D4C2"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, H - 70, "PRODUCT  /  ENGINEERING  /  OPERATIONS")
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 38)
    c.drawString(42, H - 145, "SehatSathi")
    c.setFont("Helvetica", 23)
    c.drawString(42, H - 185, "Project Blueprint")
    c.setFont("Helvetica", 12)
    c.drawString(42, H - 224, "Healthcare expense and insurance assistance")
    box(c, 42, H - 455, W - 84, 64, PALE)
    paragraph(c, "Release boundary: synthetic records only. Coverage decisions remain with the insurer.",
              56, H - 405, W - 112)
    paragraph(c, "This blueprint describes the current workflow, architecture, safeguards and deployment gates. It distinguishes working features from the steps required before real patient use.",
              42, H - 497, W - 84)
    c.setFillColor(colors.HexColor(TEAL))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(42, H - 606, "READING GUIDE")
    paragraph(c, "Product  /  Experience  /  Architecture  /  Intelligence  /  Calculations  /  Privacy  /  Deployment  /  Delivery",
              42, H - 626, W - 84)
    footer(c, 1)
    c.showPage()
    for page, (kicker, title, subtitle, sections) in enumerate(PAGES, 2):
        c.setFillColor(colors.HexColor(TEAL))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(42, H - 55, kicker.upper())
        c.setFillColor(colors.HexColor(NAVY))
        c.setFont("Helvetica-Bold", 25)
        c.drawString(42, H - 91, title)
        paragraph(c, subtitle, 42, H - 106, W - 84)
        top = H - 159
        for number, (heading, body) in enumerate(sections, 1):
            p = Paragraph(escape(body), STYLE)
            _, height = p.wrap(W - 116, H)
            card_h = height + 50
            if top - card_h < 57:
                raise ValueError(f"Content overflows page {page}")
            box(c, 42, top - card_h, W - 84, card_h, PALE if number % 2 else "#F5F8F8")
            c.setFillColor(colors.HexColor(TEAL))
            c.setFont("Helvetica-Bold", 12)
            c.drawString(58, top - 23, f"{number:02d}  {heading}")
            p.drawOn(c, 58, top - 35 - height)
            top -= card_h + 14
        footer(c, page)
        c.showPage()
    c.save()
    # Keep the existing repository link current as well.
    copyfile(OUTPUT, ROOT / "docs" / "SehatSathi_Project_Blueprint.pdf")


if __name__ == "__main__":
    build()
