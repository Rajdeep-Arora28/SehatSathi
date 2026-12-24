"""Profile management and optional SMTP backed, single use recovery codes."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import smtplib
import ssl
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from uuid import uuid4

from app import store


def email_enabled():
    return (bool(os.getenv("SEHATSAATHI_SMTP_HOST")) and bool(os.getenv("SEHATSAATHI_MAIL_FROM"))
            and len(os.getenv("SEHATSAATHI_AUTH_SECRET", "")) >= 32)


def profile(owner):
    with store.connect() as db:
        row = db.execute("SELECT display_name,email,email_verified FROM profiles WHERE owner=?", (owner,)).fetchone()
        family = db.execute("SELECT id,name,relationship FROM family_members WHERE owner=? ORDER BY name,id",
                            (owner,)).fetchall()
    return {"display_name": row["display_name"] if row else "", "email": (row["email"] or "") if row else "",
            "email_verified": bool(row["email_verified"]) if row else False, "family": [dict(m) for m in family]}


def update_profile(owner, name, email):
    email = email.strip().lower() or None
    with store.connect() as db:
        existing = db.execute("SELECT email,email_verified FROM profiles WHERE owner=?", (owner,)).fetchone()
        verified = int(bool(existing and existing["email"] == email and existing["email_verified"]))
        db.execute("INSERT INTO profiles(owner,display_name,email,email_verified) VALUES(?,?,?,?) "
                   "ON CONFLICT(owner) DO UPDATE SET display_name=excluded.display_name,email=excluded.email,"
                   "email_verified=excluded.email_verified", (owner, name.strip(), email, verified))
        if not verified:
            db.execute("DELETE FROM auth_codes WHERE owner=?", (owner,))
    return profile(owner)


def add_family(owner, name, relationship):
    member_id = str(uuid4())
    with store.connect() as db:
        db.execute("INSERT INTO family_members(id,owner,name,relationship) VALUES(?,?,?,?)",
                   (member_id, owner, name.strip(), relationship))
    return member_id


def delete_family(owner, member_id):
    with store.connect() as db:
        cursor = db.execute("DELETE FROM family_members WHERE owner=? AND id=?", (owner, member_id))
    return cursor.rowcount > 0


def limit(scope: str, identity: str, maximum: int = 5):
    # Store keyed identifiers rather than raw email addresses or IP addresses.
    secret = os.getenv("SEHATSAATHI_AUTH_SECRET", "local-rate-limit").encode()
    key = scope + ":" + hmac.new(secret, identity.encode(), hashlib.sha256).hexdigest()
    bucket = str(int(time.time()) // 900)
    with store.connect() as db:
        cursor = db.execute("INSERT INTO auth_limits(scope,bucket,count) VALUES(?,?,1) "
                            "ON CONFLICT(scope,bucket) DO UPDATE SET count=auth_limits.count+1 "
                            "WHERE auth_limits.count<?", (key, bucket, maximum))
        if not cursor.rowcount:
            raise PermissionError("Too many attempts. Try again later.")


def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()


def issue(owner, purpose, address):
    code = secrets.token_urlsafe(32)
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat()
    with store.connect() as db:
        db.execute("DELETE FROM auth_codes WHERE owner=? AND purpose=?", (owner, purpose))
        db.execute("INSERT INTO auth_codes(digest,owner,purpose,address,expires_at) VALUES(?,?,?,?,?)",
                   (digest(code), owner, purpose, address, expiry))
    return code


def deliver(address, code, purpose):
    message = EmailMessage()
    message["From"] = os.environ["SEHATSAATHI_MAIL_FROM"]
    message["To"] = address
    message["Subject"] = "SehatSathi account verification" if purpose == "verify" else "SehatSathi password reset"
    message.set_content("Enter this code in SehatSathi within 20 minutes:\n\n" + code +
                        "\n\nIf you did not request this, ignore this message.")
    with smtplib.SMTP(os.environ["SEHATSAATHI_SMTP_HOST"], int(os.getenv("SEHATSAATHI_SMTP_PORT", "587")),
                      timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.getenv("SEHATSAATHI_SMTP_USER"):
            smtp.login(os.environ["SEHATSAATHI_SMTP_USER"], os.environ["SEHATSAATHI_SMTP_PASSWORD"])
        smtp.send_message(message)


def send_code(owner, address, purpose):
    code = issue(owner, purpose, address)
    try:
        deliver(address, code, purpose)
    except Exception:
        with store.connect() as db:
            db.execute("DELETE FROM auth_codes WHERE digest=?", (digest(code),))
        raise


def reset_target(username):
    with store.connect() as db:
        row = db.execute("SELECT owner,email FROM profiles WHERE owner=? AND email_verified=1 AND email IS NOT NULL",
                         (username,)).fetchone()
    return dict(row) if row else None


def consume(code, purpose, owner=None, password=None):
    now = datetime.now(timezone.utc).isoformat()
    with store.connect() as db:
        row = db.execute("SELECT owner,address FROM auth_codes WHERE digest=? AND purpose=? AND expires_at>?",
                         (digest(code), purpose, now)).fetchone()
        if not row or (owner and row["owner"] != owner):
            return False
        target = row["owner"]
        cursor = db.execute("DELETE FROM auth_codes WHERE digest=? AND purpose=? AND expires_at>?",
                            (digest(code), purpose, now))
        if not cursor.rowcount:
            return False
        if purpose == "verify":
            cursor = db.execute("UPDATE profiles SET email_verified=1 WHERE owner=? AND email=?", (target, row["address"]))
            if not cursor.rowcount:
                return False
        elif purpose == "reset" and password:
            valid = db.execute("SELECT 1 FROM profiles WHERE owner=? AND email=? AND email_verified=1",
                               (target, row["address"])).fetchone()
            if not valid:
                return False
            salt = secrets.token_bytes(16)
            password_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000).hex()
            db.execute("UPDATE users SET password_hash=?,salt=? WHERE username=?", (password_hash, salt.hex(), target))
            db.execute("DELETE FROM sessions WHERE username=?", (target,))
            db.execute("DELETE FROM auth_codes WHERE owner=?", (target,))
    return True
