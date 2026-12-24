"""Profile, family and optional email recovery endpoints."""
import re
import secrets
import hashlib
import hmac

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app import accounts, notifications, store


class ProfileUpdate(BaseModel):
    display_name: str = Field(default="", max_length=80)
    email: str = Field(default="", max_length=254)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if value and not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_{|}~-]+@[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}", value):
            raise ValueError("Invalid email address.")
        return value


class FamilyMember(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    relationship: str = Field(pattern="^(self|spouse|child|parent|other)$")


class Code(BaseModel):
    code: str = Field(min_length=30, max_length=100)


class ResetRequest(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern="^[a-zA-Z0-9_.-]+$")


class Reset(Code):
    password: str = Field(min_length=10, max_length=200)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=10, max_length=200)


class ReadReminder(BaseModel):
    key: str = Field(min_length=1, max_length=160)


class Assignment(BaseModel):
    member_id: str | None = None


def make_router(current_owner, synthetic_only):
    router = APIRouter(prefix="/api/account")

    def throttled(scope, identity, maximum=5):
        try:
            accounts.limit(scope, identity, maximum)
        except PermissionError as exc:
            raise HTTPException(429, "Too many attempts. Try again later.") from exc

    def require_private():
        if synthetic_only:
            raise HTTPException(403, "Personal profile data is disabled on the public service.")

    def require_email():
        require_private()
        if not accounts.email_enabled():
            raise HTTPException(503, "Email delivery is not configured.")

    def ip(request):
        return request.client.host if request.client else "unknown"

    @router.get("/recovery-config")
    def recovery_config():
        return {"available": accounts.email_enabled() and not synthetic_only}

    @router.get("/profile")
    def profile(owner: str = Depends(current_owner)):
        return {**accounts.profile(owner), "email_available": accounts.email_enabled() and not synthetic_only}

    @router.put("/profile")
    def update(request: ProfileUpdate, owner: str = Depends(current_owner)):
        require_private()
        if request.email and not accounts.email_enabled():
            raise HTTPException(503, "Configure email delivery before adding an email.")
        try:
            return accounts.update_profile(owner, request.display_name, request.email)
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc) or getattr(exc, "sqlstate", "") == "23505":
                raise HTTPException(409, "Email is already in use.") from None
            raise

    @router.post("/family", status_code=201)
    def add(request: FamilyMember, owner: str = Depends(current_owner)):
        require_private()
        return {"id": accounts.add_family(owner, request.name, request.relationship)}

    @router.put("/family/{member_id}")
    def edit(member_id: str, request: FamilyMember, owner: str = Depends(current_owner)):
        require_private()
        with store.connect() as db:
            cursor = db.execute("UPDATE family_members SET name=?,relationship=? WHERE id=? AND owner=?",
                                (request.name.strip(), request.relationship, member_id, owner))
        if not cursor.rowcount:
            raise HTTPException(404, "Family member not found.")
        return {"saved": True}

    @router.delete("/family/{member_id}")
    def delete(member_id: str, owner: str = Depends(current_owner)):
        require_private()
        if not accounts.delete_family(owner, member_id):
            raise HTTPException(404, "Family member not found.")
        return {"deleted": True}

    @router.put("/documents/{doc_id}/family")
    def assign(doc_id: str, body: Assignment, owner: str = Depends(current_owner)):
        require_private()
        with store.connect() as db:
            if not db.execute("SELECT 1 FROM documents WHERE id=? AND owner=?", (doc_id, owner)).fetchone():
                raise HTTPException(404, "Document not found.")
            if body.member_id and not db.execute("SELECT 1 FROM family_members WHERE id=? AND owner=?",
                                                 (body.member_id, owner)).fetchone():
                raise HTTPException(404, "Family member not found.")
            db.execute("DELETE FROM document_family WHERE document_id=?", (doc_id,))
            if body.member_id:
                db.execute("INSERT INTO document_family(document_id,member_id) VALUES(?,?)", (doc_id, body.member_id))
        return {"saved": True}

    @router.post("/email/request", status_code=202)
    def verify_request(owner: str = Depends(current_owner)):
        require_email()
        throttled("verify", owner)
        email = accounts.profile(owner)["email"]
        if not email:
            raise HTTPException(422, "Save an email address first.")
        try:
            accounts.send_code(owner, email, "verify")
        except Exception:
            raise HTTPException(503, "Email delivery failed.") from None
        return {"sent": True}

    @router.post("/email/verify")
    def verify(request: Code, owner: str = Depends(current_owner)):
        require_email()
        throttled("verify-code", owner, 10)
        if not accounts.consume(request.code, "verify", owner=owner):
            raise HTTPException(422, "Code is invalid or expired.")
        return {"verified": True}

    @router.post("/password/reset-request", status_code=202)
    def reset_request(body: ResetRequest, request: Request, tasks: BackgroundTasks):
        require_email()
        throttled("reset-ip", ip(request), 15)
        throttled("reset-user", body.username)
        def send():
            target = accounts.reset_target(body.username)
            if target:
                try:
                    accounts.send_code(target["owner"], target["email"], "reset")
                except Exception:
                    pass  # The public response never reveals whether an account exists.
        tasks.add_task(send)
        return {"accepted": True}

    @router.post("/password/reset")
    def reset(body: Reset, request: Request):
        require_email()
        throttled("reset-code-ip", ip(request), 15)
        if not accounts.consume(body.code, "reset", password=body.password):
            raise HTTPException(422, "Code is invalid or expired.")
        return {"reset": True}

    @router.post("/password/change")
    def change(body: PasswordChange, owner: str = Depends(current_owner)):
        throttled("password-change", owner, 10)
        user = store.get_user(owner)
        salt = bytes.fromhex(user["salt"])
        check = hashlib.pbkdf2_hmac("sha256", body.current_password.encode(), salt, 310000).hex()
        if not hmac.compare_digest(check, user["password_hash"]):
            raise HTTPException(403, "Current password is incorrect.")
        salt = secrets.token_bytes(16)
        hashed = hashlib.pbkdf2_hmac("sha256", body.password.encode(), salt, 310000).hex()
        with store.connect() as db:
            db.execute("UPDATE users SET password_hash=?,salt=? WHERE username=?", (hashed, salt.hex(), owner))
            db.execute("DELETE FROM sessions WHERE username=?", (owner,))
            db.execute("DELETE FROM auth_codes WHERE owner=?", (owner,))
        return {"changed": True}

    @router.get("/notifications")
    def reminders(owner: str = Depends(current_owner)):
        return notifications.reminders(owner)

    @router.get("/audit")
    def audit_history(owner: str = Depends(current_owner)):
        from app.audit import history
        return history(owner)

    @router.post("/notifications/read")
    def read_reminder(body: ReadReminder, owner: str = Depends(current_owner)):
        if not notifications.mark_read(owner, body.key):
            raise HTTPException(404, "Reminder not found.")
        return {"read": True}

    return router
