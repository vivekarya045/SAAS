"""
Authentication routes — register, login, OTP, password reset.
"""

import os
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, current_app
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt_identity,
    set_access_cookies, unset_jwt_cookies,
)
from flask_mail import Message
import bcrypt

from app.models.user import User
from app.middleware.rate_limit import rate_limit

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/register", methods=["POST"])
@rate_limit(max_requests=10, window_seconds=60)
def register():
    data = request.get_json()
    email = data.get("email") if data else None
    password = data.get("password") if data else None

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    existing = User.find_by_email(email)
    if existing:
        return jsonify({"error": "Email already registered"}), 400

    try:
        user = User(email=email, password=password)
        user.save()
    except Exception as e:
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500

    otp = user.set_otp()

    mail_user = os.getenv("MAIL_USERNAME")
    mail_pass = os.getenv("MAIL_PASSWORD")
    sender = mail_user or "no-reply@example.com"

    email_sent = False
    if not mail_user or not mail_pass:
        user.is_verified = True
        user.otp = None
        user.otp_expires = None
        user.update()
        email_sent = True
    else:
        try:
            from flask_mail import Mail
            mail = Mail(current_app)
            msg = Message("Verify your email", sender=sender, recipients=[email])
            msg.body = f"Your OTP is: {otp}. It expires in 10 minutes."
            mail.send(msg)
            email_sent = True
        except Exception as e:
            return jsonify({
                "error": "Failed to send verification email.",
                "details": str(e),
            }), 500

    return jsonify({
        "message": "User registered successfully. Check email for OTP." if email_sent else "User registered.",
        "user": user.to_dict(),
        "email_sent": email_sent,
    }), 201


@auth_bp.route("/auth/login", methods=["POST"])
@rate_limit(max_requests=20, window_seconds=60)
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_verified:
        return jsonify({"error": "Please verify your email first."}), 403

    user.last_login = datetime.utcnow()
    user.update()

    token = create_access_token(identity=str(user._id))
    resp = jsonify({"message": "Login successful", "user": user.to_dict()})
    set_access_cookies(resp, token)
    return resp, 200


@auth_bp.route("/auth/verify-otp", methods=["POST"])
@rate_limit(max_requests=10, window_seconds=60)
def verify_otp():
    data = request.get_json()
    email = data.get("email")
    otp = data.get("otp")

    if not email or not otp:
        return jsonify({"error": "Email and OTP are required"}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({"error": "User not found"}), 404

    success, message = user.verify_otp(otp)
    if not success:
        return jsonify({"error": message}), 400

    user.last_login = datetime.utcnow()
    user.update()

    token = create_access_token(identity=str(user._id))
    resp = jsonify({"message": "Email verified and logged in!", "user": user.to_dict()})
    set_access_cookies(resp, token)
    return resp, 200


@auth_bp.route("/auth/resend-otp", methods=["POST"])
@rate_limit(max_requests=5, window_seconds=60)
def resend_otp():
    data = request.get_json()
    email = data.get("email") if data else None
    if not email:
        return jsonify({"error": "Email is required"}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({"error": "User not found"}), 404

    otp = user.set_otp()

    mail_user = os.getenv("MAIL_USERNAME")
    mail_pass = os.getenv("MAIL_PASSWORD")

    email_sent = False
    if mail_user and mail_pass:
        try:
            from flask_mail import Mail
            mail = Mail(current_app)
            msg = Message("Verify your email", sender=mail_user, recipients=[email])
            msg.body = f"Your OTP is: {otp}. It expires in 10 minutes."
            mail.send(msg)
            email_sent = True
        except Exception:
            pass

    return jsonify({
        "message": "OTP resent successfully." if email_sent else "OTP regenerated (dev-mode).",
        "email_sent": email_sent,
        "otp": None if email_sent else otp,
        "user": user.to_dict(),
    }), 200


@auth_bp.route("/auth/logout", methods=["POST"])
def logout():
    resp = jsonify({"message": "Logged out"})
    unset_jwt_cookies(resp)
    return resp, 200


@auth_bp.route("/auth/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user = User.find_by_id(get_jwt_identity())
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict())


@auth_bp.route("/auth/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    user = User.find_by_id(get_jwt_identity())
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json()
    if "name" in data:
        user.name = data["name"]
    user.update()
    return jsonify({"message": "Profile updated", "user": user.to_dict()})


@auth_bp.route("/auth/change-password", methods=["POST"])
@jwt_required()
def change_password():
    user = User.find_by_id(get_jwt_identity())
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json()
    current_pw = data.get("currentPassword")
    new_pw = data.get("newPassword")

    if not current_pw or not new_pw:
        return jsonify({"error": "Current and new password required"}), 400
    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect"}), 401
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters"}), 400

    user.set_password(new_pw)
    return jsonify({"message": "Password changed successfully"})


@auth_bp.route("/auth/forgot-password", methods=["POST"])
@rate_limit(max_requests=5, window_seconds=60)
def forgot_password():
    data = request.get_json()
    email = data.get("email") if data else None
    if not email:
        return jsonify({"error": "Email is required"}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({"error": "User not found"}), 404

    otp = user.set_otp()

    mail_user = os.getenv("MAIL_USERNAME")
    mail_pass = os.getenv("MAIL_PASSWORD")

    if not mail_user or not mail_pass:
        return jsonify({"message": "Reset OTP generated (dev mode)", "otp": otp}), 200

    try:
        from flask_mail import Mail
        mail = Mail(current_app)
        msg = Message("Password reset", sender=mail_user, recipients=[email])
        msg.body = f"Your password reset code is: {otp}. It expires in 10 minutes."
        mail.send(msg)
        return jsonify({"message": "Password reset email sent"}), 200
    except Exception as e:
        return jsonify({"error": "Failed to send email", "details": str(e)}), 500


@auth_bp.route("/auth/reset-password", methods=["POST"])
@rate_limit(max_requests=5, window_seconds=60)
def reset_password():
    data = request.get_json()
    email = data.get("email") if data else None
    token = data.get("token") if data else None
    otp = data.get("otp") if data else None
    new_password = data.get("new_password") if data else None

    if not email or not new_password or (not token and not otp):
        return jsonify({"error": "Email, new_password and token/otp required"}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({"error": "User not found"}), 404

    if token:
        ok, msg = user.verify_reset_token(token)
    elif otp:
        ok, msg = user.verify_otp(otp)
    else:
        return jsonify({"error": "Either token or otp is required"}), 400

    if not ok:
        return jsonify({"error": msg}), 400

    user.set_password(new_password)
    user.clear_reset_token()
    return jsonify({"message": "Password updated successfully"})
