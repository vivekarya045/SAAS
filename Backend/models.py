from datetime import datetime, timedelta
import bcrypt
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
import random
import secrets
import os
from dotenv import load_dotenv

# Load local .env if present
load_dotenv()

# MongoDB connection: prefer environment variable (set by docker-compose),
# fall back to docker `mongo` service host for local development.
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client['subdomain_scanner']
users_collection = db['users']

# Ensure unique email index
users_collection.create_index([('email', ASCENDING)], unique=True)

class User:
    def __init__(self, email, password=None, _id=None, password_hash=None, organization=None,
                 created_at=None, last_login=None, is_verified=False, otp=None, otp_expires=None, name=None,
                 reset_token=None, reset_expires=None):
        self.email = email
        if password_hash:
            self.password_hash = password_hash
        elif password:
            self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        else:
            raise ValueError("Either password or password_hash must be provided")

        self.organization = organization or email.split('@')[1]
        self.name = name or email.split('@')[0]
        self.created_at = created_at or datetime.utcnow()
        self.last_login = last_login
        self.is_verified = is_verified
        self.otp = otp
        self.otp_expires = otp_expires
        self.reset_token = reset_token
        self.reset_expires = reset_expires
        self._id = _id

    @staticmethod
    def find_by_email(email):
        user_data = users_collection.find_one({'email': email})
        if user_data:
            return User(
                email=user_data['email'],
                password_hash=user_data['password_hash'],
                organization=user_data['organization'],
                name=user_data.get('name'),
                created_at=user_data['created_at'],
                last_login=user_data.get('last_login'),
                is_verified=user_data.get('is_verified', False),
                otp=user_data.get('otp'),
                otp_expires=user_data.get('otp_expires'),
                _id=user_data['_id']
            )
        return None

    @staticmethod
    def find_by_id(user_id):
        try:
            user_data = users_collection.find_one({'_id': ObjectId(user_id)})
            if user_data:
                return User(
                    email=user_data['email'],
                    password_hash=user_data['password_hash'],
                    organization=user_data['organization'],
                    name=user_data.get('name'),
                    created_at=user_data['created_at'],
                    last_login=user_data.get('last_login'),
                    is_verified=user_data.get('is_verified', False),
                    otp=user_data.get('otp'),
                    otp_expires=user_data.get('otp_expires'),
                    _id=user_data['_id']
                )
        except Exception as e:
            print("Error in find_by_id:", e)
        return None

    def save(self):
        user_data = {
            'email': self.email,
            'password_hash': self.password_hash,
            'organization': self.organization,
            'name': self.name,
            'created_at': self.created_at,
            'last_login': self.last_login,
            'is_verified': self.is_verified,
            'otp': self.otp,
            'otp_expires': self.otp_expires,
            'reset_token': self.reset_token,
            'reset_expires': self.reset_expires
        }
        result = users_collection.insert_one(user_data)
        self._id = result.inserted_id
        return self

    def update(self):
        users_collection.update_one(
            {'_id': self._id},
            {'$set': {
                'password_hash': self.password_hash,
                'name': self.name,
                'last_login': self.last_login,
                'is_verified': self.is_verified,
                'otp': self.otp,
                'otp_expires': self.otp_expires,
                'reset_token': self.reset_token,
                'reset_expires': self.reset_expires
            }}
        )

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

    def to_dict(self):
        return {
            'id': str(self._id),
            'email': self.email,
            'organization': self.organization,
            'name': self.name,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_verified': self.is_verified
        }

    def set_otp(self):
        """Generate new OTP and expiry, then save."""
        self.otp = str(random.randint(100000, 999999))
        self.otp_expires = datetime.utcnow() + timedelta(minutes=10)
        self.update()
        return self.otp

    def set_reset_token(self, hours=1):
        """Generate a password reset token and expiry (default 1 hour)."""
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_expires = datetime.utcnow() + timedelta(hours=hours)
        self.update()
        return self.reset_token

    def verify_reset_token(self, token):
        """Verify provided reset token and expiry."""
        if not self.reset_token or self.reset_token != token:
            return False, 'Invalid reset token'
        if not self.reset_expires or self.reset_expires < datetime.utcnow():
            return False, 'Reset token expired'
        return True, 'Valid token'

    def clear_reset_token(self):
        self.reset_token = None
        self.reset_expires = None
        self.update()

    def set_password(self, new_password):
        """Update user's password hash and persist."""
        self.password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        # clear any reset tokens
        self.reset_token = None
        self.reset_expires = None
        self.update()

    def verify_otp(self, otp):
        """Check OTP & expiry; if valid, mark verified and clear OTP."""
        if self.otp != otp:
            return False, "Invalid OTP"
        if self.otp_expires < datetime.utcnow():
            return False, "OTP expired"
        self.is_verified = True
        self.otp = None
        self.otp_expires = None
        self.update()
        return True, "Verified successfully"
