"""Local operator provisions identities. Requests cannot choose roles or organisations."""

import argparse
import hashlib
import re
import secrets
import time
from dataclasses import dataclass

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select, delete, event
from sqlalchemy.orm import Session, with_loader_criteria

from backend.database import SessionLocal
from backend.models import Company, Document, Tender
from backend.workspace_models import (
    Account,
    Login,
    Audit,
    DocumentOwner,
    TenderOwner,
    Run,
    NoticeSource,
)

router = APIRouter()
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe(32))
USER = r"^[a-z0-9][a-z0-9._@+-]{2,95}$"


@dataclass(frozen=True)
class Identity:
    username: str
    role: str
    org: int


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def log(db, user, action, target=""):
    db.add(Audit(org=user.org, actor=user.username, action=action, target=str(target)))


def provision(db, username, role, org=1):
    if (
        not re.fullmatch(USER, username)
        or role not in ("ANALYST", "REVIEWER")
        or org < 1
    ):
        raise ValueError("Invalid username, role or company number")
    if db.get(Account, username):
        raise ValueError("Username already exists")
    code = secrets.token_urlsafe(32)
    db.add(
        Account(
            username=username,
            role=role,
            org=org,
            invitation=digest(code),
            expires=int(time.time()) + 86400,
        )
    )
    log(db, Identity("operator", "ADMIN", org), "invite", username)
    return code


def identify(db, token):
    user = db.scalar(
        select(Account)
        .join(Login)
        .where(
            Login.digest == digest(token),
            Login.expires > int(time.time()),
            Account.enabled.is_(True),
        )
    )
    if not user:
        raise HTTPException(401, "Session expired. Sign in again.")
    return Identity(user.username, user.role, user.org)


@event.listens_for(Session, "do_orm_execute")
def scope(query):
    user = query.session.info.get("identity")
    if not user or not query.is_select or query.is_column_load:
        return
    org = user.org
    query.statement = query.statement.options(
        with_loader_criteria(Company, Company.id == org),
        with_loader_criteria(Run, Run.org == org),
        with_loader_criteria(
            Document,
            Document.id.in_(
                select(DocumentOwner.document_id).where(DocumentOwner.org == org)
            ),
        ),
        with_loader_criteria(
            Tender,
            Tender.id.in_(select(NoticeSource.tender_id))
            | Tender.id.in_(
                select(TenderOwner.tender_id).where(TenderOwner.org == org)
            ),
        ),
    )


def scoped_db(request: Request):
    with SessionLocal() as db:
        db.info["identity"] = request.state.user
        yield db


class Credentials(BaseModel):
    username: str = Field(pattern=USER)
    password: SecretStr = Field(min_length=15, max_length=256)


class Registration(Credentials):
    invitation: SecretStr = Field(min_length=32, max_length=100)


class Change(BaseModel):
    current: SecretStr = Field(max_length=256)
    password: SecretStr = Field(min_length=15, max_length=256)


def verify(user, password):
    try:
        return hasher.verify(
            user.password_hash if user and user.password_hash else dummy, password
        )
    except VerifyMismatchError:
        return False


@router.post("/auth/register", status_code=201)
def register(data: Registration):
    with SessionLocal.begin() as db:
        u = db.get(Account, data.username, with_for_update=True)
        if (
            not u
            or not u.enabled
            or not u.invitation
            or u.expires <= time.time()
            or not secrets.compare_digest(
                u.invitation, digest(data.invitation.get_secret_value())
            )
        ):
            raise HTTPException(403, "Invitation invalid or expired")
        u.password_hash = hasher.hash(data.password.get_secret_value())
        u.invitation = None
        log(db, u, "register")
    return {"registered": True}


@router.post("/auth/login")
def login(data: Credentials):
    now = int(time.time())
    with SessionLocal.begin() as db:
        u = db.get(Account, data.username, with_for_update=True)
        if u and u.locked_until > now:
            raise HTTPException(429, "Temporarily locked. Try again later.")
        valid = verify(u, data.password.get_secret_value())
        if valid and u and u.enabled and u.password_hash:
            u.failures = 0
            token = secrets.token_urlsafe(32)
            db.execute(delete(Login).where(Login.expires <= now))
            db.add(
                Login(username=u.username, expires=now + 28800, digest=digest(token))
            )
            log(db, u, "login")
            return {"token": token}
        if u:
            u.failures += 1
            if u.failures >= 5:
                u.locked_until = now + 300
                u.failures = 0
            log(db, u, "login_failed")
    raise HTTPException(401, "Invalid username or password")


@router.post("/auth/logout")
def logout(request: Request, db: Session = Depends(scoped_db)):
    db.execute(delete(Login).where(Login.digest == digest(request.state.token)))
    log(db, request.state.user, "logout")
    db.commit()
    return {"signed_out": True}


@router.post("/auth/password")
def change(data: Change, request: Request, db: Session = Depends(scoped_db)):
    u = db.get(Account, request.state.user.username, with_for_update=True)
    if not verify(u, data.current.get_secret_value()):
        raise HTTPException(403, "Incorrect password")
    u.password_hash = hasher.hash(data.password.get_secret_value())
    db.execute(delete(Login).where(Login.username == u.username))
    log(db, u, "password_changed")
    db.commit()
    return {"signed_out": True}


@router.get("/audit")
def audit(request: Request, db: Session = Depends(scoped_db)):
    u = request.state.user
    q = select(Audit).where(Audit.org == u.org)
    if u.role != "REVIEWER":
        q = q.where(Audit.actor == u.username)
    return db.scalars(q.order_by(Audit.id.desc()).limit(100)).all()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["invite", "disable", "reset"])
    parser.add_argument("username")
    parser.add_argument("role", choices=["ANALYST", "REVIEWER"], nargs="?")
    parser.add_argument("--org", type=int, default=1)
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        if args.command == "invite":
            print(provision(db, args.username, args.role, args.org))
        else:
            u = db.get(Account, args.username, with_for_update=True)
            if not u:
                raise SystemExit("Unknown username")
            db.execute(delete(Login).where(Login.username == u.username))
            u.enabled = args.command == "reset"
            u.invitation = u.password_hash = None
            u.locked_until = u.failures = 0
            if u.enabled:
                code = secrets.token_urlsafe(32)
                u.invitation = digest(code)
                u.expires = int(time.time()) + 86400
                print(code)
            log(db, Identity("operator", "ADMIN", u.org), args.command, u.username)
