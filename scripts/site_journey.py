"""Exercise the shipped React web entry point using only disposable synthetic files."""
import argparse
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect
from reportlab.pdfgen.canvas import Canvas
from browser_smoke import ROOT, port, wait


def fixtures():
    pdf = io.BytesIO()
    canvas = Canvas(pdf)
    canvas.setFont("Helvetica", 18)
    canvas.drawString(60, 750, "Synthetic POLICY-QA-871")
    canvas.showPage()
    canvas.drawString(60, 750, "Room rent is subject to a daily limit in your schedule.")
    canvas.save()
    return pdf.getvalue()


def journeys(url, executable):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable)
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 940})
            page = context.new_page()
            page.set_default_timeout(15000)
            errors, outgoing = [], []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda r: outgoing.append(r.url + str(r.post_data_buffer or b'')))
            page.on('console', lambda m: print(ascii(m.text[:220])) if m.type == 'error' else None)
            page.on('dialog', lambda dialog: dialog.accept())
            def button(name):
                return page.get_by_role("button", name=name, exact=True)
            def click(name):
                button(name).first.click()
            def nav(name):
                page.locator('aside nav').get_by_text(name,exact=True).click()
            def shown(text):
                page.get_by_text(text, exact=False).first.wait_for()
            def upload(name, mime, content):
                page.locator('input[type=file]').set_input_files({"name":name, "mimeType":mime,"buffer":content})
            page.route("**/web/session", lambda route: route.fulfill(status=503))
            page.goto(url)
            shown("Your workspace is locked")
            click("Try a sample")
            assert page.locator('aside, input[type=file]').count()==0
            page.unroute("**/web/session")
            page.evaluate("sessionStorage.setItem('view','bills');sessionStorage.setItem('wasSample','yes')")
            page.reload()
            shown("Review my bill")
            assert page.locator("aside, input[type=file]").count() == 0
            for action in ["Try a sample","Review my bill","Walk through an example"]:
                click(action)
                shown("Welcome back")
                assert page.locator("aside, input[type=file]").count() == 0
                click("Close")
            for action in page.locator(".tools .tool").all():
                action.click()
                shown("Welcome back")
                click("Close")
            assert not any('/web/example' in req for req in outgoing)
            username='journey_'+uuid4().hex[:10]
            password='SyntheticTesting1!'
            def submit(action):
                dialog=page.get_by_role('dialog')
                dialog.locator('input[name=username]').fill(username)
                dialog.locator('input[name=password]').fill(password)
                dialog.get_by_role('button',name=action,exact=True).click()
                dialog.wait_for(state='hidden')
            click("Review my bill")
            click("New here? Create account")
            submit("Create account")
            page.locator('input[type=file]').wait_for(state='attached')
            upload('qa-bill.txt','text/plain', b'UNIQUE-QA-804\nRoom charge | 3200\nLab test | 850\nLab test | 850\nGrand total | 4900')
            shown('Possible duplicate')
            click('Remove 3')
            shown('Check the difference')
            click('Save review')
            click('Compare with policy')
            click('Add policy →')
            upload('qa-policy.pdf','application/pdf',fixtures())
            shown('Room rent is subject')
            click('Compare with bill')
            click('Compare documents')
            shown('Page 2')
            click('Prepare a claim →')
            click('Create checklist')
            page.get_by_role('checkbox').first.click()
            expect(page.get_by_role('checkbox').first).to_be_checked()
            shown('1/8')
            with page.expect_download() as file:
                click('CSV')
            assert 'Policy copy,true' in file.value.path().read_text(encoding='utf8').replace('"','')
            page.reload()
            shown('1/8')
            nav('Ask Sathi')
            click('What does my policy say about room rent?')
            shown('Page 2')
            nav('Overview')
            shown('₹4,050')
            assert page.get_by_role("dialog").count() == 0
            shown('₹4,050')
            assert 'sehatsathi=' not in page.evaluate('document.cookie')
            page.reload()
            shown('₹4,050')
            click('Sample workspace')
            shown('Sample records')
            nav('Hospital bills')
            click('Save review')
            click('Compare with policy')
            click('Compare documents')
            shown('Page 1')
            click('Prepare a claim →')
            click('Create checklist')
            page.get_by_role('checkbox').first.click()
            expect(page.get_by_role('checkbox').first).to_be_checked()
            shown('1/8')
            nav('Ask Sathi')
            click('What does my policy say about room rent?')
            shown('Page 1')
            nav('Settings')
            with page.expect_download() as file:
                page.get_by_role('link',name='PDF',exact=True).first.click()
            assert file.value.path().read_bytes().startswith(b'%PDF')
            click('My documents')
            shown('₹4,050')
            other = page.context.new_page()
            other.goto(url)
            other.locator("aside").wait_for()
            click('Sign out')
            other.get_by_role("button", name="Sign in", exact=True).wait_for()
            assert other.locator("aside").count()==0
            other.close()
            click('Sign in')
            submit('Sign in')
            shown('₹4,050')
            nav('Hospital bills')
            click('Add bill')
            # Render high contrast synthetic text as an image for real local OCR.
            image=page.evaluate("""() => {
                const c=document.createElement('canvas'); c.width=1200; c.height=360;
                const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1200,360);
                ctx.font='44px Arial';ctx.fillStyle='black';
                ['Hospital bill','Room charge    2400','Medicine    200'].forEach((s,i)=>ctx.fillText(s,65,85+80*i));
                return c.toDataURL().split(',')[1]
            }""")
            import base64
            upload('qa-scan.png','image/png',base64.b64decode(image))
            page.get_by_text('₹2,600',exact=True).first.wait_for(timeout=60000)
            click('Save review')
            shown('Compare with policy')
            page.set_viewport_size({'width':390,'height':844})
            click('Menu')
            nav('Overview')
            shown('₹6,650')
            click('Menu')
            click('Switch to Hindi')
            shown('अवलोकन')
            nav('दावे')
            shown('1/8')
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert not any(any(v in line for v in ['UNIQUE-QA-804','POLICY-QA-871','qa-bill.txt','qa-policy.pdf','qa-scan.png']) for line in outgoing)
            assert all(line.startswith(url) for line in outgoing)
            assert not errors,errors
            page.context.clear_cookies()
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.locator('aside').wait_for(state='detached')
            page.reload()
            page.locator('.hero').wait_for()
            assert page.locator('aside, input[type=file]').count()==0
            print('Browser journey passed. Sign-in gate, OCR, PDF evidence, private storage, sign-in, sample API, claims, exports and Hindi.')
        except Exception:
            print(ascii(page.locator('body').inner_text()[-1300:]))
            print(ascii(errors))
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    args=argparse.ArgumentParser()
    args.add_argument('--executable')
    opts=args.parse_args()
    with tempfile.TemporaryDirectory(prefix="sehatsathi-site-",ignore_cleanup_errors=True) as temp:
        env={k:v for k,v in os.environ.items() if not k.startswith(("SEHATSAATHI_","RENDER","DATABASE_URL"))}
        env.update(SEHATSAATHI_DB=str(Path(temp)/"qa.sqlite3"),SEHATSAATHI_SYNTHETIC_ONLY="true",
                   SEHATSAATHI_WORKER_ENABLED="false",PORT=str(port()))
        url="http://127.0.0.1:"+env["PORT"]
        process=subprocess.Popen([sys.executable,"-m","app.serve"],env=env,cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            wait(url+"/health/ready",[process])
            journeys(url,opts.executable)
        finally:
            process.terminate()
            process.wait(timeout=10)
