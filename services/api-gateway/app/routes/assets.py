"""
Asset management routes — CRUD for company assets.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson import ObjectId

from app.models.user import User

assets_bp = Blueprint("assets", __name__)


def _get_db():
    from flask import current_app
    return current_app.config["MONGO_DB"]


@assets_bp.route("/api/assets", methods=["POST"])
@jwt_required()
def save_assets():
    """Save a new asset group (company with domains, IPs, endpoints)."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400

    company_name = data.get("companyName", "")
    domains = data.get("domains", [])
    ip_addresses = data.get("ipAddresses", [])
    endpoints = data.get("endpoints", [])

    if not company_name:
        return jsonify({"error": "Company name is required"}), 400
    if not domains and not ip_addresses and not endpoints:
        return jsonify({"error": "At least one asset (domain, IP, or endpoint) must be provided"}), 400

    asset_doc = {
        "user_id": user_id,
        "org": user.organization,
        "companyName": company_name,
        "domains": [d for d in domains if d],
        "ipAddresses": [ip for ip in ip_addresses if ip],
        "endpoints": [e for e in endpoints if e],
        "shodanKey": data.get("shodanKey", ""),
        "fofaKey": data.get("fofaKey", ""),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }

    result = db.assets.insert_one(asset_doc)
    return jsonify({"message": "Assets saved successfully", "asset_id": str(result.inserted_id)}), 201


@assets_bp.route("/api/assets", methods=["GET"])
@jwt_required()
def get_assets():
    """List all assets for the current user."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    assets = list(db.assets.find({"user_id": user_id}).sort("created_at", -1))
    for asset in assets:
        asset["_id"] = str(asset["_id"])
    return jsonify(assets), 200


@assets_bp.route("/api/assets/<asset_id>", methods=["DELETE"])
@jwt_required()
def delete_asset(asset_id):
    """Delete an asset by ID (owner only)."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        result = db.assets.delete_one({"_id": ObjectId(asset_id), "user_id": user_id})
        if result.deleted_count == 0:
            return jsonify({"error": "Asset not found or unauthorized"}), 404
        return jsonify({"message": "Asset deleted successfully"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
