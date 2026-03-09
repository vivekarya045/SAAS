"""
User model — MongoDB-backed user accounts with OTP + password reset support.
"""

from datetime import datetime, timedelta
import bcrypt
from pymongo import MongoClient, ASCENDING
from bson import ObjectId
import random
import secrets
import os

mongo_uri = os.getenv("MONGO_URI", "mongodb://mongo:27017/")
_client = MongoClient(mongo_uri)
_db = _client["subdomain_scanner"]
users_collection = _db["users"]

users_collection.create_index([("email", ASCENDING)], unique=True)


class User:
    def __init__(self, email, password=None, _id=None, password_hash=None,
                 organization=None, created_at=None, last_login=None,
                 is_verified=False, otp=None, otp_expires=None, name=None,
                 reset_token=None, reset_expires=None):
        self.email = email
        if password_hash:
            self.password_hash = password_hash
        elif password:
            self.password_hash = bcrypt.hashpw(
                password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")
        else:
            raise ValueError("Either password or password_hash must be provided")
        self.organization = organization or email.split("@")[1]
        self.name = name or email.split("@")[0]
        self.created_at = created_at or datetime.utcnow()
        self.last_login = last_login
        self.is_verified = is_verified
        self.otp = otp
        self.otp_expires = otp_expires
        self.reset_token = reset_token
        self.reset_expires = reset_expires
        self._id = _id

    # ── Finders ───────────────────────────────────────────────────
    @staticmethod
    def find_by_email(email):
        data = users_collection.find_one({"email": email})
        return User._from_doc(data) if data else None

    @staticmethod
    def find_by_id(user_id):
        try:
            data = users_collection.find_one({"_id": ObjectId(user_id)})
            return User._from_doc(data) if data else None
        except Exception:
            return None

    @staticmethod
    def _from_doc(doc):
        return User(
            email=doc["email"],
            password_hash=doc["password_hash"],
            organization=doc["organization"],
            name=doc.get("name"),
            created_at=doc["created_at"],
            last_login=doc.get("last_login"),
            is_verified=doc.get("is_verified", False),
            otp=doc.get("otp"),
            otp_expires=doc.get("otp_expires"),
            _id=doc["_id"],
            reset_token=doc.get("reset_token"),
            reset_expires=doc.get("reset_expires"),
        )

    # ── Persistence ───────────────────────────────────────────────
    def save(self):
        doc = {
            "email": self.email,
            "password_hash": self.password_hash,
            "organization": self.organization,
            "name": self.name,
            "created_at": self.created_at,
            "last_login": self.last_login,
            "is_verified": self.is_verified,
            "otp": self.otp,
            "otp_expires": self.otp_expires,
            "reset_token": self.reset_token,
            "reset_expires": self.reset_expires,
        }
        result = users_collection.insert_one(doc)
        self._id = result.inserted_id
        return self

    def update(self):
        users_collection.update_one(
            {"_id": self._id},
            {"$set": {
                "password_hash": self.password_hash,
                "name": self.name,
                "last_login": self.last_login,
                "is_verified": self.is_verified,
                "otp": self.otp,
                "otp_expires": self.otp_expires,
                "reset_token": self.reset_token,
                "reset_expires": self.reset_expires,
            }},
        )

    def check_password(self, password):
        return bcrypt.checkpw(
            password.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    def to_dict(self):
        return {
            "id": str(self._id),
            "email": self.email,
            "organization": self.organization,
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "is_verified": self.is_verified,
        }

    # ── OTP ───────────────────────────────────────────────────────
    def set_otp(self):
        self.otp = str(random.randint(100000, 999999))
        self.otp_expires = datetime.utcnow() + timedelta(minutes=10)
        self.update()
        return self.otp

    def verify_otp(self, otp):
        if self.otp != otp:
            return False, "Invalid OTP"
        if self.otp_expires < datetime.utcnow():
            return False, "OTP expired"
        self.is_verified = True
        self.otp = None
        self.otp_expires = None
        self.update()
        return True, "Verified successfully"

    # ── Password reset ────────────────────────────────────────────
    def set_reset_token(self, hours=1):
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_expires = datetime.utcnow() + timedelta(hours=hours)
        self.update()
        return self.reset_token

    def verify_reset_token(self, token):
        if not self.reset_token or self.reset_token != token:
            return False, "Invalid reset token"
        if not self.reset_expires or self.reset_expires < datetime.utcnow():
            return False, "Reset token expired"
        return True, "Valid token"

    def clear_reset_token(self):
        self.reset_token = None
        self.reset_expires = None
        self.update()

    def set_password(self, new_password):
        self.password_hash = bcrypt.hashpw(
            new_password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        self.reset_token = None
        self.reset_expires = None
        self.update()
