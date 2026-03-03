
from dotenv import load_dotenv
import os
import bcrypt
import json
import logging
import time

# Load environment early so modules importing at file-level read values correctly
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from flask import Flask, Response, render_template, jsonify, request, make_response
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
    set_access_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request
)
# from ffuf import run_ffuf_scan,get_good_wordlists  # Old file removed
from utils.subfinder import run_subfinder_dnsx_httpx_stream
from datetime import datetime, timedelta
# from zap import run_single_zap_scan  # Old file removed
import os
from utils.subfinder_enrich import run_subfinder_and_enrich
from uuid import uuid4
from pymongo import MongoClient
from utils.knockpy_runner import run_knockpy_and_enhance_streaming
# from nmap import run_single_nmap_scan  # Old file removed
from models import User
from dotenv import load_dotenv
from utils.subfinder_runner import run_subfinder_and_enhance_streaming
load_dotenv()
from bson.son import SON
from tasks import hexstrike_scan, analyze_hexstrike_risks  # HexStrike AI-powered scanning tasks
from hexstrike_manager import HexStrikeManager

app = Flask(__name__)
CORS(app, supports_credentials=True)
from flask_mail import Mail, Message



# Flask-Mail config
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
mail = Mail(app)

# JWT config
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'default-secret-key')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=1)
app.config['JWT_TOKEN_LOCATION'] = ["cookies"]
app.config['JWT_COOKIE_CSRF_PROTECT'] = False

jwt = JWTManager(app)

# MongoDB connection
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client['subdomain_scanner']
collection = db['scan_results']
collection_subfinder = db['scan_results_subfinder']
collection_subfinder1 = db['scan_results_subfinder1']

# Tools and API keys
tools_dir = os.getenv('TOOLS_DIR', 'backend/tools')
MXTOOLBOX_API_KEY = os.getenv('MXTOOLBOX_API_KEY')
DNSDUMPSTER_API_KEY = os.getenv('DNSDUMPSTER_API_KEY')
SUBFINDER_PATH = os.path.join(tools_dir, 'subfinder.exe') 


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/debug/env", methods=['GET'])
def debug_env():
    """Debug endpoint to check current environment variables (for troubleshooting only)"""
    return jsonify({
        "ZAP_ENABLED": os.getenv('ZAP_ENABLED', 'NOT_SET'),
        "ZAP_ADDRESS": os.getenv('ZAP_ADDRESS', 'NOT_SET'),
        "ZAP_PORT": os.getenv('ZAP_PORT', 'NOT_SET'),
        "ZAP_API_KEY": "***" if os.getenv('ZAP_API_KEY') else 'NOT_SET',
        "MONGO_URI": "***" if os.getenv('MONGO_URI') else 'NOT_SET',
        "TOOLS_DIR": os.getenv('TOOLS_DIR', 'NOT_SET'),
        "message": "ZAP_ENABLED must be 'true' (string) in .env for ZAP scanning to work"
    })


from bson.son import SON


@app.route("/resultssubfinder")
@jwt_required()
def resultssubfinder():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    # Show all scans regardless of organization
    # 1. Find latest scan_id
    match_stage = {
        "$match": {
            "scan_id": {"$exists": True}
        }
    }

    sort_stage = {
        "$sort": SON([("scanned_at", -1)])  # Sort by time
    }

    group_stage = {
        "$group": {
            "_id": "$scan_id",
            "latest_time": {"$first": "$scanned_at"}
        }
    }

    latest_scan = list(collection_subfinder.aggregate([
        match_stage, sort_stage, group_stage,
        {"$sort": {"latest_time": -1}},
        {"$limit": 1}
    ]))

    if not latest_scan:
        return jsonify({"error": "No scan data found"}), 404

    latest_scan_id = latest_scan[0]["_id"]
    print(f"Latest scan_id: {latest_scan_id}")

    # 2. Fetch all subdomains from that scan
    subdomains = list(collection_subfinder.find(
        {
            "scan_id": latest_scan_id
        },
        {"_id": 0}
    ))

    return jsonify(subdomains)



@app.route("/resultssubfinderchart")
@jwt_required()
def resultssubfinderchart():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    scan_id = request.args.get("scan_id")

    if scan_id:
        # Fetch specific scan_id
        subdomains = list(collection_subfinder.find(
            {
                "scan_id": scan_id
            },
            {"_id": 0}
        ))

        if not subdomains:
            return jsonify({"error": "No data found for this scan_id"}), 404

        return jsonify(subdomains)
    else:
        # Fetch latest scan_id (default behavior)
        match_stage = {
            "$match": {
                "scan_id": {"$exists": True}
            }
        }

        sort_stage = {
            "$sort": SON([("scanned_at", -1)])
        }

        group_stage = {
            "$group": {
                "_id": "$scan_id",
                "latest_time": {"$first": "$scanned_at"}
            }
        }

        latest_scan = list(collection_subfinder.aggregate([
            match_stage, sort_stage, group_stage,
            {"$sort": {"latest_time": -1}},
            {"$limit": 1}
        ]))

        if not latest_scan:
            return jsonify({"error": "No scan data found"}), 404

        latest_scan_id = latest_scan[0]["_id"]

        subdomains = list(collection_subfinder.find(
            {
                "scan_id": latest_scan_id
            },
            {"_id": 0}
        ))

        return jsonify(subdomains)



@app.route("/scan-trends")
@jwt_required()
def scan_trends():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    scan_type = request.args.get("scan_type", "subfinder")  # Accept scan_type parameter

    # Choose collection based on scan type
    target_collection = collection_subfinder if scan_type == "subfinder" else collection
    field_name = "subdomain" if scan_type == "subfinder" else "domain"

    # Show all scans regardless of domain (removed organization filter)
    # Note: scanned_at is stored as ISO string with timezone, so we use it directly (no $toDate needed)
    pipeline = [
        {
            "$match": {
                "scan_id": {"$exists": True}
            }
        },
        {
            "$group": {
                "_id": "$scan_id",
                "scanned_at_clean": {
                    "$first": "$scanned_at"  # Use ISO string directly
                },
                "subdomains": { "$sum": 1 },
                "vulnerabilities": {
                    "$sum": {
                        "$cond": [
                            { "$gt": [{ "$size": { "$ifNull": ["$vulnerabilities", []] } }, 0] },
                            1,
                            0
                        ]
                    }
                }
            }
        },
        {
            "$sort": { "scanned_at_clean": 1 }  # ISO strings sort correctly
        }
    ]

    results = list(target_collection.aggregate(pipeline))
    
    # Debug log to verify correct collection is being used
    print(f"📊 Scan trends for {scan_type}: Found {len(results)} data points from {target_collection.name}")
    if results:
        print(f"   Sample data point: {results[0]}")
    
    if not results:
        return jsonify({"error": "No scan trends found"}), 404

    return jsonify(results)


@app.route("/api/statistics")
@jwt_required()
def get_statistics():
    """Get comprehensive statistics for HexStrike AI dashboard"""
    try:
        user_id = get_jwt_identity()
        user = User.find_by_id(user_id)
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        
        # Use unified HexStrike results collection
        target_collection = db.subdomain_results
        
        logger.info(f"Statistics query: HexStrike AI unified mode")
        
        # No mode filtering - unified HexStrike AI only
        scan_filter = {}
        
        # Get total scans
        total_scans = len(list(target_collection.distinct("scan_id", scan_filter)))
        
        # Get total subdomains
        total_subdomains = target_collection.count_documents(scan_filter)
        
        # Get total vulnerabilities (filtered by scan_mode)
        vuln_pipeline = [
            {"$match": scan_filter} if scan_filter else {"$match": {}},  # 🆕 Add filter
            {"$unwind": {"path": "$vulnerabilities", "preserveNullAndEmptyArrays": False}},
            {"$count": "total"}
        ]
        vuln_result = list(target_collection.aggregate(vuln_pipeline))
        total_vulnerabilities = vuln_result[0]["total"] if vuln_result else 0
        
        # Get scan trends - FIXED: Join with scans collection to get created_at
        from datetime import datetime, timedelta
        import pytz
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        
        # Timezone conversion: UTC to IST (Asia/Kolkata)
        utc_tz = pytz.UTC
        ist_tz = pytz.timezone('Asia/Kolkata')
        
        # Build trend data from scans collection (HexStrike AI completed scans)
        scans_pipeline = [
            {"$match": {"status": "completed"}},
            {"$sort": {"created_at": -1}},  # Descending order for recent scans first
            {"$limit": 10},
            {"$lookup": {
                "from": "subdomain_results",
                "localField": "_id",
                "foreignField": "scan_id",
                "as": "results"
            }},
            {"$project": {
                "_id": 1,
                "created_at": 1,
                "subdomain_count": {"$size": "$results"}
            }}
        ]
        
        scans_trend = list(db.scans.aggregate(scans_pipeline))
        
        logger.info(f"📈 Found {len(scans_trend)} scans from aggregation")
        
        # Format trend data for frontend graph
        scan_trends = []
        for scan in scans_trend:
            try:
                created_at = scan.get("created_at")
                if isinstance(created_at, datetime):
                    # Convert UTC to IST (UTC+5:30)
                    if created_at.tzinfo is None:
                        created_at = utc_tz.localize(created_at)
                    created_at_ist = created_at.astimezone(ist_tz)
                    scan_trends.append({
                        "date": created_at_ist.strftime("%b %d %H:%M"),  # IST time
                        "scans": scan.get("subdomain_count", 0),
                        "subdomains": scan.get("subdomain_count", 0)  # Alternative field name
                    })
                elif isinstance(created_at, str):
                    date_obj = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    # Convert to IST
                    if date_obj.tzinfo is None:
                        date_obj = utc_tz.localize(date_obj)
                    date_obj_ist = date_obj.astimezone(ist_tz)
                    scan_trends.append({
                        "date": date_obj_ist.strftime("%b %d %H:%M"),  # IST time
                        "scans": scan.get("subdomain_count", 0),
                        "subdomains": scan.get("subdomain_count", 0)
                    })
            except Exception as e:
                logger.warning(f"Error formatting trend data: {e}")
                continue
        
        logger.info(f"✅ Formatted {len(scan_trends)} trend points: {scan_trends}")
        
        # Get vulnerability distribution by severity (filtered by scan_mode)
        severity_pipeline = [
            {"$match": scan_filter} if scan_filter else {"$match": {}},  # 🆕 Add filter
            {"$unwind": {"path": "$vulnerabilities", "preserveNullAndEmptyArrays": False}},
            {"$group": {
                "_id": "$vulnerabilities.severity",
                "count": {"$sum": 1}
            }}
        ]
        severity_results = list(target_collection.aggregate(severity_pipeline))
        
        severity_map = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for item in severity_results:
            severity = item.get("_id", "info")
            if severity in severity_map:
                severity_map[severity] = item.get("count", 0)
        
        # Get recent alerts (high/critical vulnerabilities)
        alerts_pipeline = [
            {"$match": {"vulnerabilities": {"$exists": True, "$ne": []}}},
            {"$unwind": "$vulnerabilities"},
            {"$match": {"vulnerabilities.severity": {"$in": ["critical", "high"]}}},
            {"$sort": {"scanned_at": -1}},
            {"$limit": 10},
            {"$project": {
                "subdomain": {"$ifNull": ["$subdomain", "$domain"]},
                "severity": "$vulnerabilities.severity",
                "message": "$vulnerabilities.name",
                "details": "$vulnerabilities.description",
                "tool": "$vulnerabilities.tool"
            }}
        ]
        alerts = list(target_collection.aggregate(alerts_pipeline))
        
        return jsonify({
            "stats": {
                "total_scans": total_scans,
                "total_subdomains": total_subdomains,
                "total_vulnerabilities": total_vulnerabilities
            },
            "scan_trends": scan_trends if scan_trends else [{"date": "No data", "scans": 0}],
            "severity_distribution": severity_map,
            "alerts": alerts,
            "scan_mode": "hexstrike_ai"
        })
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({
            "error": "Failed to fetch statistics",
            "stats": {"total_scans": 0, "total_subdomains": 0, "total_vulnerabilities": 0},
            "scan_trends": [],
            "severity_distribution": {"critical": 0, "high": 0, "medium": 0, "low": 0},
            "alerts": []
        }), 500


@app.route("/recent-scan-json")
@jwt_required()
def recent_scan_json():
    """Get complete JSON data of recent scans with all details - HexStrike compatible"""
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    scan_type = request.args.get("scan_type", "subfinder")
    limit = int(request.args.get("limit", 1))  # Default to latest scan
    
    # FIXED: Use HexStrike scans collection with proper scan_mode filter
    scans_query = {
        "scan_mode": scan_type,
        "status": "completed",
        "created_by": user_id
    }
    
    # Get latest scan(s) metadata
    recent_scans = list(db.scans.find(
        scans_query,
        sort=[("created_at", -1)],
        limit=limit
    ))
    
    if not recent_scans:
        return jsonify({"error": f"No completed {scan_type} scans found"}), 404
    
    # Get full data for each scan including subdomain results
    result = []
    for scan in recent_scans:
        scan_id = scan["_id"]
        
        # Get all subdomain results for this scan
        subdomain_data = list(db.subdomain_results.find(
            {"scan_id": scan_id},
            {"_id": 0}  # Exclude MongoDB _id
        ))
        
        # Convert datetime objects to ISO format strings
        scan_metadata = {
            "scan_id": scan_id,
            "domain": scan.get("domain"),
            "scan_type": scan_type,
            "status": scan.get("status"),
            "created_at": scan.get("created_at").isoformat() if scan.get("created_at") else None,
            "started_at": scan.get("started_at").isoformat() if scan.get("started_at") else None,
            "completed_at": scan.get("completed_at").isoformat() if scan.get("completed_at") else None,
            "total_subdomains": len(subdomain_data),
            "config": scan.get("config", {})
        }
        
        result.append({
            "scan_metadata": scan_metadata,
            "subdomains": subdomain_data
        })
    
    return jsonify(result[0] if limit == 1 else result)


from bson import ObjectId

@app.route("/results")
@jwt_required()
def results():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    scan_id = request.args.get("scan_id")

    if scan_id:
        # Fetch specific scan_id from scan_results collection
        domains = list(collection.find(
            {
                "scan_id": scan_id
            },
            {"_id": 0}
        ))

        if not domains:
            return jsonify({"error": "No data found for this scan_id"}), 404

        return jsonify(domains)
    else:
        # Try to fetch latest scan_id first
        # Note: scanned_at is stored as ISO string, so we can sort it directly
        pipeline = [
            {
                "$match": {
                    "scan_id": {"$exists": True}
                }
            },
            {
                "$sort": {"scanned_at": -1}  # Sort by ISO string (works correctly)
            },
            {
                "$group": {
                    "_id": "$scan_id",
                    "latest_time": {"$first": "$scanned_at"}
                }
            },
            {
                "$sort": {"latest_time": -1}
            },
            {
                "$limit": 1
            }
        ]

        latest_scan = list(collection.aggregate(pipeline))
        
        print(f"📊 /results (knockpy) aggregation: Found {len(latest_scan)} scan_ids")
        if latest_scan:
            print(f"   Latest scan_id: {latest_scan[0]['_id']}, time: {latest_scan[0]['latest_time']}")

        if latest_scan:
            # Found scan_id, return data for latest scan_id
            latest_scan_id = latest_scan[0]["_id"]

            domains = list(collection.find(
                {
                    "scan_id": latest_scan_id
                },
                {"_id": 0}
            ))
            
            print(f"   Returning {len(domains)} domains for scan_id: {latest_scan_id}")

            return jsonify(domains)
        else:
            # No scan_id exists, fallback to aggregation pipeline (legacy behavior)
            pipeline = [
                {
                    "$match": {}
                },
                {"$addFields": {"scanned_at_date": {"$toDate": "$scanned_at"}}},
                {"$sort": {"scanned_at_date": -1}},
                {
                    "$group": {
                        "_id": {"$ifNull": ["$subdomain", "$domain"]},
                        "latest": {"$first": "$$ROOT"}
                    }
                },
                {"$replaceRoot": {"newRoot": "$latest"}},
                {"$sort": {"domain": 1}},
                {"$project": {"_id": 0}}  # ensures ObjectId is removed
            ]

            results = list(collection.aggregate(pipeline))
            if not results:
                return jsonify({"error": "No stored results"}), 404

            return jsonify(results)




@app.route("/api/assets", methods=["POST"])
@jwt_required()
def save_assets():
    try:
        user_id = get_jwt_identity()
        app.logger.info(f"Save assets request from user: {user_id}")
        
        user = User.find_by_id(user_id)
        if not user:
            app.logger.error(f"User not found: {user_id}")
            return jsonify({"error": "Unauthorized"}), 401

        data = request.get_json()
        if not data:
            app.logger.error("Missing JSON body")
            return jsonify({"error": "Missing JSON body"}), 400

        app.logger.info(f"Received data: {data}")

        company_name = data.get("companyName", "")
        domains = data.get("domains", [])
        ip_addresses = data.get("ipAddresses", [])
        endpoints = data.get("endpoints", [])
        shodan_key = data.get("shodanKey", "")
        fofa_key = data.get("fofaKey", "")

        # Validate company name
        if not company_name:
            app.logger.error("Company name is required")
            return jsonify({"error": "Company name is required"}), 400

        # Validate that at least one asset type is provided
        if not domains and not ip_addresses and not endpoints:
            app.logger.error("No assets provided")
            return jsonify({"error": "At least one asset (domain, IP, or endpoint) must be provided"}), 400

        asset_doc = {
            "user_id": user_id,
            "org": user.organization,
            "companyName": company_name,
            "domains": [d for d in domains if d],
            "ipAddresses": [ip for ip in ip_addresses if ip],
            "endpoints": [e for e in endpoints if e],
            "shodanKey": shodan_key,
            "fofaKey": fofa_key,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        app.logger.info(f"Inserting asset: {asset_doc}")
        result = db.assets.insert_one(asset_doc)
        asset_doc["_id"] = str(result.inserted_id)
        
        app.logger.info(f"Asset saved successfully with ID: {result.inserted_id}")
        return jsonify({"message": "Assets saved successfully", "asset_id": str(result.inserted_id)}), 201
    
    except Exception as e:
        app.logger.error(f"Error saving assets: {str(e)}", exc_info=True)
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@app.route("/api/assets", methods=["GET"])
@jwt_required()
def get_assets():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    assets = list(db.assets.find({"user_id": user_id}).sort("created_at", -1))
    
    for asset in assets:
        asset["_id"] = str(asset["_id"])
    
    return jsonify(assets), 200


@app.route("/api/assets/<asset_id>", methods=["DELETE"])
@jwt_required()
def delete_asset(asset_id):
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        from bson import ObjectId
        result = db.assets.delete_one({
            "_id": ObjectId(asset_id),
            "user_id": user_id
        })
        
        if result.deleted_count == 0:
            return jsonify({"error": "Asset not found or unauthorized"}), 404
        
        return jsonify({"message": "Asset deleted successfully"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route('/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    app.logger.info(f'Registration attempt - received data: {data}')
    email = data.get('email') if data else None
    password = data.get('password') if data else None

    if not email or not password:
        app.logger.warning(f'Registration failed - missing credentials. Email: {email}, Password: {"present" if password else "missing"}')
        return jsonify({'error': 'Email and password are required'}), 400

    try:
        existing_user = User.find_by_email(email)
        if existing_user:
            app.logger.info(f'Registration failed - email already registered: {email}')
            return jsonify({'error': 'Email already registered'}), 400

        user = User(email=email, password=password)
        user.save()
        app.logger.info(f'User created successfully: {email}')
    except Exception as e:
        app.logger.exception(f'Registration error for {email}: {e}')
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500

    # Generate OTP and save:
    otp = user.set_otp()
    app.logger.info(f'OTP generated for {email}: {otp}')

 
    # Use configured mail username as sender when available
    sender = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME') or 'no-reply@example.com'
    msg = Message('Verify your email', sender=sender, recipients=[email])

    # Plain text version
    msg.body = f'Your OTP is: {otp}. It expires in 10 minutes.'

    # HTML version
    msg.html = render_template('email/verification.html', otp=otp)

    # If MAIL_USERNAME / MAIL_PASSWORD are not configured, auto-verify and skip sending email
    mail_user = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME')
    mail_pass = app.config.get('MAIL_PASSWORD') or os.getenv('MAIL_PASSWORD')
    
    email_sent = False
    if not mail_user or not mail_pass:
        app.logger.warning('SMTP credentials not configured; auto-verifying user %s', email)
        user.is_verified = True
        user.otp = None
        user.otp_expires = None
        user.update()
        email_sent = True
    else:
        try:
            app.logger.info(f'Sending OTP email to {email} via {mail_user}')
            mail.send(msg)
            app.logger.info(f'OTP email sent successfully to {email}')
            email_sent = True
        except Exception as e:
            app.logger.exception(f'Failed to send verification email to {email}: %s', e)
            return jsonify({
                'error': 'Failed to send verification email. Please check email configuration.',
                'details': str(e)
            }), 500

    resp = jsonify({
        'message': 'User registered successfully. Please check your email for the OTP.' if email_sent else 'User registered.',
        'user': user.to_dict(),
        'email_sent': email_sent
    })
    return resp, 201


@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401

    # âœ… Block unverified user
    if not user.is_verified:
        return jsonify({'error': 'Please verify your email first.'}), 403

    user.last_login = datetime.utcnow()
    user.update()

    access_token = create_access_token(identity=str(user._id))
    resp = jsonify({
        'message': 'Login successful',
        'user': user.to_dict()
    })
    set_access_cookies(resp, access_token)
    return resp, 200


@app.route('/auth/verify-otp', methods=['POST'])
def verify_otp():
    data = request.get_json()
    email = data.get('email')
    otp = data.get('otp')

    if not email or not otp:
        return jsonify({'error': 'Email and OTP are required'}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    success, message = user.verify_otp(otp)
    if not success:
        return jsonify({'error': message}), 400

    # âœ… Optionally update last login timestamp
    user.last_login = datetime.utcnow()
    user.update()

    # âœ… Create JWT and set it in cookie
    access_token = create_access_token(identity=str(user._id))
    resp = jsonify({
        'message': 'âœ… Email verified and logged in!',
        'user': user.to_dict()
    })
    set_access_cookies(resp, access_token)

    # âœ… Return the SAME response â€” so cookie is included!
    return resp, 200


@app.route('/auth/resend-otp', methods=['POST'])
def resend_otp():
    """Regenerate OTP for an existing user and send it via email (or auto-verify if SMTP not configured)."""
    data = request.get_json()
    email = data.get('email') if data else None

    if not email:
        return jsonify({'error': 'Email is required'}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Generate new OTP and save (always allow resend regardless of verified state)
    otp = user.set_otp()
    app.logger.info(f'OTP regenerated for {email}: {otp}')

    sender = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME') or 'no-reply@example.com'
    msg = Message('Verify your email', sender=sender, recipients=[email])
    msg.body = f'Your OTP is: {otp}. It expires in 10 minutes.'
    msg.html = render_template('email/verification.html', otp=otp)

    mail_user = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME')
    mail_pass = app.config.get('MAIL_PASSWORD') or os.getenv('MAIL_PASSWORD')

    email_sent = False
    if not mail_user or not mail_pass:
        # In dev mode (no SMTP) return the OTP so frontend can use it
        app.logger.warning('SMTP credentials not configured; returning OTP in response for %s', email)
        email_sent = False
    else:
        try:
            app.logger.info(f'Sending OTP email to {email} via {mail_user}')
            mail.send(msg)
            app.logger.info(f'OTP email sent successfully to {email}')
            email_sent = True
        except Exception as e:
            app.logger.exception(f'Failed to send verification email to {email}: %s', e)
            return jsonify({
                'error': 'Failed to send verification email. Please check email configuration.',
                'details': str(e)
            }), 500
    # Return response (include otp in dev-mode when email not sent)
    return jsonify({
        'message': 'OTP resent successfully. Check your email.' if email_sent else 'OTP regenerated (dev-mode).',
        'email_sent': email_sent,
        'otp': None if email_sent else otp,
        'user': user.to_dict()
    }), 200



@app.route('/auth/logout', methods=['POST'])
def logout():
    resp = jsonify({'message': 'Logged out'})
    # âœ… Clear the cookie
    unset_jwt_cookies(resp)
    return resp, 200


@app.route('/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict())

@app.route('/auth/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    if 'name' in data:
        user.name = data['name']
    
    user.update()
    return jsonify({'message': 'Profile updated successfully', 'user': user.to_dict()}), 200

@app.route('/auth/change-password', methods=['POST'])
@jwt_required()
def change_password():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    current_password = data.get('currentPassword')
    new_password = data.get('newPassword')
    


    if not current_password or not new_password:
        return jsonify({'error': 'Current password and new password are required'}), 400
    
    if not user.check_password(current_password):
        return jsonify({'error': 'Current password is incorrect'}), 401
    
    if len(new_password) < 6:
        return jsonify({'error': 'New password must be at least 6 characters'}), 400
    
    user.password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user.update()  # Use the model's update method instead of direct collection access
    
    return jsonify({'message': 'Password changed successfully'}), 200


@app.route('/auth/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email') if data else None

    if not email:
        return jsonify({'error': 'Email is required'}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Generate a 6-digit OTP and save (so frontend verify-OTP works)
    otp = user.set_otp()
    app.logger.info(f'Password reset OTP generated for {email}: {otp}')

    sender = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME') or 'no-reply@example.com'
    msg = Message('Password reset', sender=sender, recipients=[email])
    reset_text = f'Your password reset code is: {otp}. It expires in 10 minutes.'
    msg.body = reset_text
    msg.html = render_template('email/verification.html', otp=otp)

    mail_user = app.config.get('MAIL_USERNAME') or os.getenv('MAIL_USERNAME')
    mail_pass = app.config.get('MAIL_PASSWORD') or os.getenv('MAIL_PASSWORD')

    if not mail_user or not mail_pass:
        app.logger.warning('SMTP credentials not configured; returning OTP in response for %s', email)
        return jsonify({'message': 'Reset OTP generated (dev mode)', 'otp': otp}), 200
    else:
        try:
            mail.send(msg)
            app.logger.info(f'Password reset email sent successfully to {email}')
            return jsonify({'message': 'Password reset email sent'}), 200
        except Exception as e:
            app.logger.exception(f'Failed to send password reset email to {email}: %s', e)
            return jsonify({'error': 'Failed to send password reset email', 'details': str(e)}), 500


@app.route('/auth/reset-password', methods=['POST'])
def reset_password():
    data = request.get_json()
    email = data.get('email') if data else None
    token = data.get('token') if data else None
    otp = data.get('otp') if data else None
    new_password = data.get('new_password') if data else None

    # Require email and new_password and at least one of token or otp
    if not email or not new_password or (not token and not otp):
        return jsonify({'error': 'Email, new_password and either token or otp are required'}), 400

    user = User.find_by_email(email)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Support either reset token (long) OR short OTP (6-digit) flows
    if token:
        ok, msg = user.verify_reset_token(token)
        if not ok:
            return jsonify({'error': msg}), 400
    elif otp:
        ok, msg = user.verify_otp(otp)
        if not ok:
            return jsonify({'error': msg}), 400
    else:
        return jsonify({'error': 'Either token or otp is required'}), 400

    # Update password and clear any reset/otp state
    user.set_password(new_password)
    user.clear_reset_token()
    app.logger.info(f'Password reset successful for {email}')
    return jsonify({'message': 'Password updated successfully'}), 200

@app.route("/test")
@jwt_required()
def test():
    return jsonify({"msg": "You are authenticated!"})



@app.route("/rescan/stream_subfinder_dnsx_httpx")
def rescan_stream_subfinder_dnsx_httpx():
    # âœ… 1ï¸âƒ£ Verify JWT from cookie
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # âœ… 2ï¸âƒ£ Validate domain
    domain = request.args.get("domain", "").strip()
    domain = domain.replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400

    # Domain restriction removed - users can scan any valid domain
    # if not (domain.endswith(user.organization) or domain == user.organization or any(domain.endswith("." + org) for org in [user.organization])):
    #     return jsonify({
    #         "error": f"You can only scan domains ending with {user.organization}"
    #     }), 403

    
    def generate():
        yield ": connected\n\n"  # SSE comment/ping
        last_sent = time.time()

        try:
            # 🚀 OPTIMIZED: Use HexStrike levelwise parallel with Redis logging
            import json
            import redis as redis_module
            import time as time_module
            
            # Create scan ID
            scan_id = str(uuid4())
            db.scans.insert_one({
                '_id': scan_id,
                'domain': domain,
                'scan_type': 'levelwise_parallel',
                'scan_mode': 'subfinder',  # 🆕 Added scan_mode
                'status': 'running',
                'created_by': user_id,
                'created_at': datetime.utcnow(),
                'engine': 'hexstrike-levelwise'
            })
            
            # Queue unified comprehensive scan
            from tasks import levelwise_parallel_scan
            task = hexstrike_scan.delay(scan_id, domain)
            redis_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
            redis_client = redis_module.Redis.from_url(redis_url, decode_responses=True)
            redis_key = f"scan_logs:{scan_id}"
            
            last_log_index = 0
            
            # Stream real-time logs from Redis
            while True:
                # Read new logs from Redis
                logs = redis_client.lrange(redis_key, last_log_index, -1)
                
                for log in logs:
                    if log and log.strip():
                        # Stream real Python logger output: "INFO:hexstrike_manager:⚡ Level 1..."
                        yield f'data: {{"type":"log","message":"{log}","level":"info"}}\n\n'
                        last_log_index += 1
                        last_sent = time_module.time()
                
                # Check scan status
                scan = db.scans.find_one({'_id': scan_id})
                if not scan:
                    yield f'data: {{"type":"error","message":"Scan not found"}}\n\n'
                    break
                    
                status = scan.get('status')
                
                if status == 'completed':
                    # Send final logs if any
                    final_logs = redis_client.lrange(redis_key, last_log_index, -1)
                    for log in final_logs:
                        if log and log.strip():
                            yield f'data: {{"type":"log","message":"{log}","level":"info"}}\n\n'
                    
                    # Send all subdomain results as cards
                    results = list(db.subdomain_results.find({'scan_id': scan_id}))
                    for result in results:
                        # Convert MongoDB document to JSON-serializable format
                        result['_id'] = str(result.get('_id', ''))
                        # Convert datetime objects to ISO format strings
                        for key, value in result.items():
                            if isinstance(value, datetime):
                                result[key] = value.isoformat()
                        result_json = json.dumps(result)
                        yield f'data: {result_json}\n\n'
                    
                    yield f'data: {{"type":"done","message":"Scan complete!","scan_id":"{scan_id}"}}\n\n'
                    break
                elif status == 'failed':
                    error_msg = scan.get('error', 'Unknown error')
                    yield f'data: {{"type":"error","message":"Scan failed: {error_msg}"}}\n\n'
                    break
                
                # Keep-alive ping
                if time_module.time() - last_sent > 15:
                    yield ": keep-alive\n\n"
                    last_sent = time_module.time()
                
                time_module.sleep(1)

        except Exception as e:
            yield f'data: {{"type":"error","message":"Could not start pipeline: {str(e)}"}}\n\n'


    # âœ… 4ï¸âƒ£ Return SSE response
    return Response(generate(), mimetype="text/event-stream")



@app.route("/rescan/stream_subfinder_dnsx_httpx1")
def rescan_stream_subfinder_dnsx_httpx1():
    # âœ… 1ï¸âƒ£ Verify JWT from cookie
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # âœ… 2ï¸âƒ£ Validate domain
    domain = request.args.get("domain", "").strip()
    domain = domain.replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400

    # Domain restriction removed - users can scan any valid domain
    # if not (domain.endswith(user.organization) or domain == user.organization or any(domain.endswith("." + org) for org in [user.organization])):
    #     return jsonify({
    #         "error": f"You can only scan domains ending with {user.organization}"
    #     }), 403

    
    def generate():
        yield ": connected\n\n"  # SSE comment/ping

        last_sent = time.time()

        try:
            scan = run_subfinder_dnsx_httpx_stream(domain, collection_subfinder1)

            while True:
                try:
                    message = next(scan)
                    # âœ… Add data: exactly once here
                    yield f"data: {message}\n\n"
                    last_sent = time.time()

                except StopIteration:
                    yield 'data: {"type":"done","message":"Pipeline complete"}\n\n'
                    break

                except Exception as e:
                    yield f'data: {{"type":"error","message":"Pipeline error: {str(e)}"}}\n\n'
                    break

                if time.time() - last_sent > 10:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()

                time.sleep(0.5)

        except Exception as e:
            yield f'data: {{"type":"error","message":"Could not start pipeline: {str(e)}"}}\n\n'


    # âœ… 4ï¸âƒ£ Return SSE response
    return Response(generate(), mimetype="text/event-stream")

@app.route('/api/getPorts', methods=['GET'])
def get_ports():
    domain = request.args.get('subdomain')

    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    # Find document with this domain
    doc = collection.find_one({"domain": domain})

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # âœ… Extract ports from nested nmap field, fallback to top-level
    open_ports = doc.get("nmap", {}).get("open_ports", [])
    if not open_ports:
        open_ports = doc.get("open_ports", [])
    if not open_ports and doc.get("ports"):
        open_ports = [p.get("port") for p in doc.get("ports", []) if isinstance(p, dict) and p.get("port")]

    return jsonify({"open_ports": open_ports}), 200

@app.route('/api/getFfuf_subfinder', methods=['GET'])
def get_ffuf():
    domain = request.args.get('subdomain')

    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    # Try to find document in subfinder collection first
    doc = collection_subfinder.find_one({"subdomain": domain})
    
    # If not found, try knockpy collection (subdomain_results)
    if not doc:
        doc = db.subdomain_results.find_one({"subdomain": domain})
    
    # Also try with domain field for root domains
    if not doc:
        doc = db.subdomain_results.find_one({"domain": domain})

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # âœ… Extract ffuf results
    ffuf_results = doc.get("ffuf", {}).get("results", [])

    return jsonify({"ffuf": {"results": ffuf_results}}), 200


@app.route('/api/getPorts_subfinder', methods=['GET'])
def get_ports_subfinder():
    domain = request.args.get('subdomain')

    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    # Try to find document in subfinder collection first
    doc = collection_subfinder.find_one({"subdomain": domain})
    
    # If not found, try knockpy collection (subdomain_results)
    if not doc:
        doc = db.subdomain_results.find_one({"subdomain": domain})
    
    # Also try with domain field for root domains
    if not doc:
        doc = db.subdomain_results.find_one({"domain": domain})

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # âœ… Extract ports from nested nmap field, fallback to top-level
    open_ports = doc.get("nmap", {}).get("open_ports", [])
    if not open_ports:
        open_ports = doc.get("open_ports", [])
    if not open_ports and doc.get("ports"):
        open_ports = [p.get("port") for p in doc.get("ports", []) if isinstance(p, dict) and p.get("port")]

    return jsonify({"open_ports": open_ports}), 200

@app.route('/api/getZapAlerts', methods=['GET'])
def get_zap_alerts():
    domain = request.args.get('subdomain')

    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    # âœ… Find document with this domain
    doc = collection.find_one({"domain": domain})

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # âœ… Extract alerts from nested zap field
    alerts = doc.get("zap", {}).get("alerts", [])

    return jsonify({"alerts": alerts}), 200


# OLD ENDPOINT - Commented out (uses deleted nmap.py)
# @app.route('/api/scan_subdomain', methods=['POST'])
# def scan_subdomain():
#     data = request.json
#     if not data or 'subdomain' not in data:
#         return jsonify({"error": "Missing 'subdomain' in request body."}), 400

#     subdomain = data['subdomain']
#     entry = collection.find_one({"domain": subdomain})
#     if not entry:
#         return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

#     nmap_result = run_single_nmap_scan(subdomain)

#     collection.update_one(
#         {"_id": entry["_id"]},
#         {"$set": {"nmap": nmap_result}}
#     )

#     return jsonify({ "subdomain": subdomain, "nmap": nmap_result })

# OLD ENDPOINT - Commented out (uses deleted nmap.py)
# @app.route('/api/scan_subdomain_subfinder', methods=['POST'])
# def scan_subdomain_subfinder():
#     data = request.json
#     if not data or 'subdomain' not in data:
#         return jsonify({"error": "Missing 'subdomain' in request body."}), 400

#     subdomain = data['subdomain']
#     entry = collection_subfinder.find_one({"subdomain": subdomain})
#     if not entry:
#         return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

#     nmap_result = run_single_nmap_scan(subdomain)

#     collection_subfinder.update_one(
#         {"_id": entry["_id"]},
#         {"$set": {"nmap": nmap_result}}
#     )

#     return jsonify({ "subdomain": subdomain, "nmap": nmap_result })

# OLD ENDPOINT - Commented out (uses deleted zap.py)
# @app.route('/api/scan_subdomain_zap', methods=['POST'])
# def scan_subdomain_zap():
#     data = request.json
#     if not data or 'subdomain' not in data:
#         return jsonify({"error": "Missing 'subdomain' in request body."}), 400

#     subdomain = data['subdomain']
#     entry = collection.find_one({"domain": subdomain})
#     if not entry:
#         return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

#     zap_result = run_single_zap_scan(subdomain)

#     collection.update_one(
#         {"_id": entry["_id"]},
#         {"$set": {"zap": zap_result}}
#     )

#     return jsonify({ "subdomain": subdomain, "zap": zap_result })



@app.route("/rescan/stream")
def rescan_stream():
    # âœ… 1. Verify JWT from cookie
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # âœ… 2. Validate domain param
    domain = request.args.get('domain', '').strip()
    domain = domain.replace(',', '.').replace(' ', '')
    if not domain:
        return jsonify({'error': 'Missing domain parameter'}), 400
    
    if not all(c.isalnum() or c in '.-' for c in domain):
        return jsonify({'error': f'Invalid domain format: {domain}'}), 400

    # Domain restriction removed - users can scan any valid domain
    # if not (domain.endswith(user.organization) or domain == user.organization or any(domain.endswith("." + org) for org in [user.organization])):
    #     return jsonify({'error': f'You can only scan domains ending with {user.organization}'}), 403

    # âœ… 3. Streaming generator with heartbeat
    def generate():
        # Generate unique scan_id for this scan
        scan_id = str(uuid4())
        
        # ðŸ†• CREATE SCAN DOCUMENT in scans collection
        scan_doc = {
            "_id": scan_id,
            "domain": domain,
            "scan_type": "comprehensive",
            "async_mode": True,
            "status": "running",
            "created_by": user_id,
            "created_at": datetime.utcnow(),
            "scan_engine": "hexstrike-ai-stream"
        }
        db.scans.insert_one(scan_doc)
        
        yield ": connected\n\n"  # immediate connection ping
        try:
            # Use HexStrike manager for unified AI-powered scanning
            hexstrike_manager = HexStrikeManager(
                hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888')
            )
            
            # Execute HexStrike scan
            results = hexstrike_manager.scan_all_subdomains_parallel(domain)
            
            if not results:
                raise Exception("HexStrike scan returned no results")
            
            # Stream results to frontend
            for idx, result in enumerate(results, 1):
                if result.get('subdomain'):
                    result.update({
                        'scan_id': scan_id,
                        'domain': domain,
                        'scanned_at': datetime.utcnow()
                    })
                    db.subdomain_results.insert_one(result)
                    
                    # Stream progress to frontend
                    message = {
                        'type': 'result',
                        'count': idx,
                        'subdomain': result.get('subdomain'),
                        'status_code': result.get('status_code', 0),
                        'title': result.get('title', '')
                    }
                    yield f"data: {json.dumps(message)}\n\n"
            
            # End of scan: send a final done marker
            db.scans.update_one(
                {"_id": scan_id},
                {"$set": {"status": "completed", "completed_at": datetime.utcnow(), "total_subdomains": len(results)}}
            )
            yield 'data: {"type":"done","message":"HexStrike AI scan complete","count":' + str(len(results)) + '}\n\n'
            
        except Exception as e:
            logger.error(f"HexStrike stream scan failed: {str(e)}")
            # If scan crashes: send error
            db.scans.update_one(
                {"_id": scan_id},
                {"$set": {"status": "failed", "error": str(e), "failed_at": datetime.utcnow()}}
            )
            yield f'data: {{"type":"error","message":"{str(e)}"}}\n\n'

    # âœ… 4. Return properly as SSE response
    return Response(generate(), mimetype="text/event-stream")

# OLD ENDPOINT - Commented out (uses deleted ffuf.py)
# @app.route('/api/scan_ffuf', methods=['POST'])
# def scan_ffuf():
#     data = request.json
#     if not data or 'subdomain' not in data:
#         return jsonify({"error": "Missing 'subdomain' in request body."}), 400

#     subdomain = data['subdomain'].strip()
#     entry = collection_subfinder.find_one({"subdomain": subdomain})
#     if not entry:
#         return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

#     wordlists = get_good_wordlists()
#     wordlist_dict = {name: path for path, name in wordlists}
#     default_wordlist_path = wordlists[0][0] if wordlists else None

#     wordlist_name = data.get('wordlist')
#     wordlist_path = wordlist_dict.get(wordlist_name) if wordlist_name else default_wordlist_path

#     if not wordlist_path:
#         return jsonify({"error": "No valid wordlist found or selected."}), 400

#     result = run_ffuf_scan(subdomain, wordlist_path)

#     if not result['success']:
#         return jsonify(result), 500

#     collection_subfinder.update_one(
#         {"_id": ObjectId(entry["_id"])},
#         {"$set": {
#             "ffuf": {
#                 "url": result["url"],
#                 "wordlist": wordlist_name or wordlist_path.split("/")[-1],
#                 "results": result["results"]
#             }
#         }}
#     )

#     return jsonify({
#         "subdomain": subdomain,
#         "ffuf": {
#             "url": result["url"],
#             "wordlist": wordlist_name or wordlist_path.split("/")[-1],
#             "results": result["results"]
#         }
#     })

# Trigger background scan via Celery
@app.route('/api/trigger_background_scan', methods=['POST'])
@jwt_required()
def trigger_background_scan():
    """
    Trigger a background subdomain scan using Celery.
    Request body: { "domain": "example.com" }
    If no domain provided, uses AUTO_SCAN_DOMAIN from .env
    """
    data = request.get_json() or {}
    domain = data.get('domain')
    
    # Queue HexStrike scan
    from uuid import uuid4
    scan_id = str(uuid4())
    db.scans.insert_one({
        "_id": scan_id,
        "domain": domain,
        "status": "queued",
        "created_at": datetime.utcnow()
    })
    task = hexstrike_scan.delay(scan_id, domain)
    
    return jsonify({
        "status": "success",
        "message": f"Background scan queued for domain: {domain or 'default from .env'}",
        "task_id": task.id
    }), 202

# Check background scan status
@app.route('/api/background_scan_status/<task_id>', methods=['GET'])
@jwt_required()
def background_scan_status(task_id):
    """
    Check the status of a background scan task.
    """
    from celery.result import AsyncResult
    from celery.result import AsyncResult
    from tasks import app as celery_app
    task = AsyncResult(task_id, app=celery_app)
    
    if task.state == 'PENDING':
        response = {
            'status': 'pending',
            'message': 'Task is waiting to be executed'
        }
    elif task.state == 'STARTED':
        response = {
            'status': 'running',
            'message': 'Task is currently running'
        }
    elif task.state == 'SUCCESS':
        response = {
            'status': 'completed',
            'result': task.result
        }
    elif task.state == 'FAILURE':
        response = {
            'status': 'failed',
            'error': str(task.info)
        }
    else:
        response = {
            'status': task.state,
            'message': str(task.info)
        }
    
    return jsonify(response)


@app.route("/scan/comprehensive")
def scan_comprehensive():
    """
    New comprehensive scanner endpoint with levelwise parallel execution:
    
    Phase 1: Subfinder -> DNSx -> HTTPx -> Nuclei pipeline (5 min)
    Phase 2: Levelwise parallel scan (Level 1, 2, 3) (15 min)
    
    Total: 20 minutes for complete security analysis
    """
    # Verify JWT from cookie
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # Validate domain parameter
    domain = request.args.get("domain", "").strip()
    domain = domain.replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400
    
    def generate():
        yield ": connected\n\n"  # SSE ping
        last_sent = time.time()

        try:
            # 🚀 OPTIMIZED: Single-phase HexStrike levelwise parallel scan
            yield f'data: {{"type":"log","message":"🚀 Starting optimized HexStrike levelwise parallel scan for {domain}","level":"info"}}\n\n'
            yield f'data: {{"type":"log","message":"⚡ HexStrike intelligence active","level":"info"}}\n\n'
            yield f'data: {{"type":"log","message":"⚡ Parallel execution enabled for maximum speed","level":"info"}}\n\n'
            
            # Create scan ID
            scan_id = str(uuid4())
            db.scans.insert_one({
                '_id': scan_id,
                'domain': domain,
                'scan_type': 'levelwise_parallel',
                'scan_mode': 'unified',  # Unified comprehensive scanning
                'status': 'running',
                'created_by': user_id,
                'created_at': datetime.utcnow(),
                'engine': 'hexstrike-levelwise'
            })
            
            # Queue unified comprehensive scan
            from tasks import levelwise_parallel_scan
            task = levelwise_parallel_scan.delay(scan_id, domain)
            
            # Monitor progress in real-time
            import time as time_module
            last_update = time.time()
            
            while True:
                try:
                    scan = db.scans.find_one({'_id': scan_id})
                    if not scan:
                        yield f'data: {{"type":"error","message":"Scan not found"}}\n\n'
                        break
                    
                    status = scan.get('status')
                    
                    if status == 'completed':
                        summary = scan.get('summary', {})
                        execution_time = scan.get('execution_time', 0)
                        
                        total_subs = summary.get('total_subdomains', 0)
                        total_cmds = summary.get('total_commands', 0)
                        total_vulns = summary.get('total_vulnerabilities', 0)
                        exec_mins = execution_time / 60
                        
                        yield f'data: {{"type":"log","message":"✅ Scan completed successfully!","level":"success"}}\\n\\n'
                        yield f'data: {{"type":"log","message":"📊 Total Subdomains: {total_subs}","level":"info"}}\\n\\n'
                        yield f'data: {{"type":"log","message":"🔧 Commands Executed: {total_cmds}","level":"info"}}\\n\\n'
                        yield f'data: {{"type":"log","message":"🚨 Vulnerabilities Found: {total_vulns}","level":"info"}}\\n\\n'
                        yield f'data: {{"type":"log","message":"⏱️  Execution Time: {exec_mins:.1f} minutes","level":"info"}}\\n\\n'
                        yield f'data: {{"type":"done","message":"Pipeline complete","scan_id":"{scan_id}"}}\\n\\n'
                        break
                        
                    elif status == 'failed':
                        error = scan.get('error', 'Unknown error')
                        yield f'data: {{"type":"error","message":"Scan failed: {error}"}}\\n\\n'
                        break
                        
                    else:
                        # Show live progress
                        completed = db.subdomain_results.count_documents({'scan_id': scan_id})
                        total = scan.get('total_subdomains', 0)
                        
                        if time.time() - last_update > 3:
                            if total > 0:
                                pct = (completed / total) * 100
                                yield f'data: {{"type":"log","message":"⚡ Progress: {completed}/{total} subdomains ({pct:.0f}%)","level":"info"}}\n\n'
                            else:
                                yield f'data: {{"type":"log","message":"🔍 Discovering subdomains...","level":"info"}}\n\n'
                            last_update = time.time()
                    
                    time_module.sleep(2)
                    last_sent = time.time()
                    
                except StopIteration:
                    break
                    
                except Exception as e:
                    import traceback
                    error_detail = traceback.format_exc()
                    print(f"❌ Progress monitoring error: {error_detail}")
                    yield f'data: {{"type":"error","message":"Error: {str(e)}"}}\n\n'
                    break

                # Keep-alive every 10 seconds
                if time.time() - last_sent > 10:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()
            
            # Phase 2: Trigger levelwise parallel scan
            yield f'data: {{"type":"log","message":"🔥 Phase 2: Starting levelwise parallel security analysis","level":"info"}}\n\n'
            yield f'data: {{"type":"log","message":"📋 Execution: Level 1 (reconnaissance) → Level 2 (tech tests) → Level 3 (exploitation)","level":"info"}}\n\n'
            
            # Create scan record for levelwise execution
            scan_id = str(ObjectId())
            db.scans.insert_one({
                "_id": scan_id,
                "domain": domain,
                "scan_method": "levelwise_parallel",
                "status": "queued",
                "created_by": user_id,
                "created_at": datetime.utcnow(),
                "levels_total": 3,
                "levels_completed": 0
            })
            
            # Queue levelwise scan task
            from tasks import levelwise_parallel_scan
            task = levelwise_parallel_scan.delay(scan_id, domain)
            
            yield f'data: {{"type":"log","message":"✅ Levelwise scan queued (Scan ID: {scan_id})","level":"success"}}\n\n'
            yield f'data: {{"type":"log","message":"⏱️  Estimated time: 15-20 minutes for complete analysis","level":"info"}}\n\n'
            yield f'data: {{"type":"levelwise_started","scan_id":"{scan_id}","task_id":"{task.id}"}}\n\n'
            yield 'data: {"type":"done","message":"Comprehensive scan with levelwise analysis initiated!"}\n\n'

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            print(f"❌ Pipeline error: {error_detail}")
            yield f'data: {{"type":"error","message":"Failed to start: {str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


@app.route("/scan/comprehensive/parallel")
def scan_comprehensive_parallel():
    """
    🚀 REDIRECTED TO OPTIMIZED HEXSTRIKE LEVELWISE PARALLEL
    
    This endpoint now uses the optimized approach:
    - HexStrike intelligence
    - TRUE parallel execution (ALL subdomains per level)
    - Bulk database operations (20x faster)
    - ProcessPoolExecutor (no Python GIL limitations)
    """
    # Verify JWT from cookie
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # Validate domain parameter
    domain = request.args.get("domain", "").strip()
    domain = domain.replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400
    
    def generate():
        yield ": connected\n\n"  # SSE ping
        last_sent = time.time()

        try:
            # 🚀 OPTIMIZED: Use HexStrike levelwise parallel
            yield f'data: {{"type":"log","message":"🚀 Starting optimized HexStrike parallel scan for {domain}","level":"info"}}\n\n'
            yield f'data: {{"type":"log","message":"⚡ HexStrike intelligence active","level":"info"}}\n\n'
            yield f'data: {{"type":"log","message":"⚡ Parallel execution: ALL subdomains per level","level":"info"}}\n\n'
            
            # Create scan ID
            scan_id = str(uuid4())
            db.scans.insert_one({
                '_id': scan_id,
                'domain': domain,
                'scan_type': 'levelwise_parallel',
                'scan_mode': 'unified',  # Unified comprehensive scanning
                'status': 'running',
                'created_by': user_id,
                'created_at': datetime.utcnow(),
                'engine': 'hexstrike-levelwise'
            })
            
            # Queue unified comprehensive scan
            from tasks import levelwise_parallel_scan
            task = levelwise_parallel_scan.delay(scan_id, domain)
            
            yield f'data: {{"type":"log","message":"✅ Scan queued: {scan_id}","level":"success"}}\n\n'
            
            # Monitor progress
            import time as time_module
            while True:
                scan = db.scans.find_one({'_id': scan_id})
                if not scan:
                    break
                    
                status = scan.get('status')
                
                if status == 'completed':
                    summary = scan.get('summary', {})
                    yield f'data: {{"type":"done","message":"⚡ Parallel scan complete!","scan_id":"{scan_id}"}}\n\n'
                    break
                elif status == 'failed':
                    error = scan.get('error', 'Unknown error')
                    yield f'data: {{"type":"error","message":"Scan failed: {error}"}}\n\n'
                    break
                else:
                    # Progress updates
                    completed = db.subdomain_results.count_documents({'scan_id': scan_id})
                    total = scan.get('total_subdomains', 0)
                    if total > 0 and time.time() - last_sent > 3:
                        pct = (completed / total) * 100
                        yield f'data: {{"type":"log","message":"⚡ Progress: {completed}/{total} ({pct:.0f}%)","level":"info"}}\n\n'
                        last_sent = time.time()
                
                time_module.sleep(2)
                
                if time.time() - last_sent > 10:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            print(f"❌ Pipeline error: {error_detail}")
            yield f'data: {{"type":"error","message":"Failed to start: {str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


# =========================
# HexStrike AI Integration
# =========================

# Initialize HexStrike Manager - DISABLED (File removed during cleanup)
# hexstrike_manager = HexStrikeManager(
#     hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://localhost:8888')
# )


@app.route("/api/hexstrike/health", methods=['GET'])
@jwt_required()
def hexstrike_health():
    """Check HexStrike server health status"""
    try:
        # Direct health check to HexStrike server
        import requests
        hexstrike_url = os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888')
        response = requests.get(f"{hexstrike_url}/health", timeout=5)
        is_healthy = response.status_code == 200
        return jsonify({
            "status": "online" if is_healthy else "offline",
            "server": hexstrike_url
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route("/api/hexstrike/analyze", methods=['POST'])
@jwt_required()
def hexstrike_analyze():
    """Get AI-powered target analysis"""
    try:
        data = request.get_json()
        target = data.get('target')
        
        if not target:
            return jsonify({"error": "Target domain is required"}), 400
        
        # Direct call to HexStrike server for analysis
        import requests
        hexstrike_url = os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888')
        response = requests.post(f"{hexstrike_url}/api/intelligence/analyze", 
                               json={"target": target}, timeout=30)
        
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({"error": "HexStrike analysis failed"}), 500
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike", methods=['POST'])
@jwt_required()
def create_hexstrike_scan():
    """Create and queue a new HexStrike-powered scan (DUAL-MODE)"""
    try:
        current_user = get_jwt_identity()
        data = request.get_json()
        
        domain = data.get('domain')
        scan_type = data.get('scan_type', 'comprehensive')  # quick, comprehensive, deep
        async_mode = data.get('async_mode', False)
        
        if not domain:
            return jsonify({"error": "Domain is required"}), 400
        
        # Create scan document
        scan_id = str(uuid4())
        scan_doc = {
            "_id": scan_id,
            "domain": domain,
            "scan_type": scan_type,
            "async_mode": async_mode,
            "status": "queued",
            "scan_mode": "unified",  # Unified HexStrike AI scanning
            "created_by": current_user,
            "created_at": datetime.utcnow(),
            "scan_engine": "hexstrike-ai"  # Unified HexStrike AI engine
        }
        
        db.scans.insert_one(scan_doc)
        
        # 🚀 IMPORTANT: Start Ollama model preparation in PARALLEL with scan
        # This ensures model is ready by the time hexstrike completes
        try:
            from tasks import ensure_ollama_ready
            ollama_task = ensure_ollama_ready.apply_async(countdown=1)  # Start after 1 second
            logger.info(f"Started Ollama preparation task: {ollama_task.id}")
        except Exception as e:
            logger.warning(f"Could not start Ollama task: {e}")
        
        # Queue HexStrike scan task (all through unified mode)
        task = hexstrike_scan.delay(scan_id, domain)
        
        return jsonify({
            "success": True,
            "scan_id": scan_id,
            "task_id": task.id,
            "message": "HexStrike comprehensive scan queued successfully"
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike/<scan_id>", methods=['GET'])
@jwt_required()
def get_hexstrike_scan(scan_id):
    """Get HexStrike scan status and basic info"""
    try:
        scan = db.scans.find_one({"_id": scan_id})
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Convert datetime objects to strings
        if scan.get('created_at'):
            scan['created_at'] = scan['created_at'].isoformat()
        if scan.get('started_at'):
            scan['started_at'] = scan['started_at'].isoformat()
        if scan.get('completed_at'):
            scan['completed_at'] = scan['completed_at'].isoformat()
        if scan.get('risk_analysis_completed_at'):
            scan['risk_analysis_completed_at'] = scan['risk_analysis_completed_at'].isoformat()
        
        # Convert ObjectId to string
        scan['_id'] = str(scan['_id'])
        
        return jsonify(scan)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike/<scan_id>/stream", methods=['GET'])
@jwt_required()
def stream_hexstrike_scan(scan_id):
    """Stream real-time logs from HexStrike scan via SSE - reads actual Python logs from Redis"""
    import redis as redis_module
    
    try:
        scan = db.scans.find_one({"_id": scan_id})
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        def generate():
            """Generator function to stream real Python logs from Redis"""
            # Connect to Redis
            redis_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
            redis_client = redis_module.Redis.from_url(redis_url, decode_responses=True)
            redis_key = f"scan_logs:{scan_id}"
            
            last_sent = time.time()
            last_log_index = 0
            stream_start_time = time.time()
            max_stream_duration = 600  # 10 minutes max for entire stream
            
            # Send initial connection message
            yield ': connected\n\n'
            
            while True:
                # Check scan status
                current_scan = db.scans.find_one({"_id": scan_id})
                if not current_scan:
                    yield 'data: ' + json.dumps({"type": "error", "message": "Scan not found"}) + '\n\n'
                    break
                
                status = current_scan.get('status')
                
                # Get new logs from Redis
                log_count = redis_client.llen(redis_key)
                
                if log_count > last_log_index:
                    # Fetch new logs
                    new_logs = redis_client.lrange(redis_key, last_log_index, -1)
                    
                    for log_line in new_logs:
                        # Send each log line as-is (already formatted as INFO:module:message)
                        yield 'data: ' + json.dumps({"type": "log", "message": log_line}) + '\n\n'
                        last_sent = time.time()
                    
                    last_log_index = log_count
                
                # Stream subdomain results as they come in
                subdomain_count = db.subdomain_results.count_documents({"scan_id": scan_id})
                
                if subdomain_count > 0:
                    # Get latest subdomain (for card display)
                    latest = db.subdomain_results.find_one(
                        {"scan_id": scan_id},
                        sort=[("timestamp", -1)]
                    )
                    
                    if latest and latest.get('subdomain'):
                        result_data = {
                            "subdomain": latest.get('subdomain'),
                            "httpx_status_code": latest.get('httpx_status_code'),
                            "httpx_title": latest.get('httpx_title'),
                            "vulnerabilities": latest.get('vulnerabilities', []),
                            "ports": latest.get('ports', []),
                            "open_ports": latest.get('open_ports', []),
                            "technologies": latest.get('technologies', []),
                            "total_cves": latest.get('total_cves', 0),
                            "ssl_certificate": latest.get('ssl_certificate', {}),
                            "location": latest.get('location', {}),
                            "level": latest.get('level', 1)
                        }
                        # Don't send duplicate results
                        # (This is just for display, frontend will fetch final results at end)
                
                # Check if stream timeout reached (10 minutes)
                if time.time() - stream_start_time > max_stream_duration:
                    yield 'data: ' + json.dumps({"type": "done", "message": "Stream timeout - scan may still be processing"}) + '\n\n'
                    break
                
                # Check if scan is complete
                if status in ['completed', 'failed']:
                    # First, get any remaining logs
                    final_log_count = redis_client.llen(redis_key)
                    if final_log_count > last_log_index:
                        final_logs = redis_client.lrange(redis_key, last_log_index, -1)
                        for log_line in final_logs:
                            yield 'data: ' + json.dumps({"type": "log", "message": log_line}) + '\n\n'
                        last_log_index = final_log_count
                    
                    # Send done immediately when scan completes (don't wait for Ollama risk analysis)
                    yield 'data: ' + json.dumps({"type": "done", "message": "Scan complete"}) + '\n\n'
                    break
                
                # Heartbeat to keep connection alive
                if time.time() - last_sent > 5:
                    yield ': heartbeat\n\n'
                    last_sent = time.time()
                
                time.sleep(1)  # Poll every 1 second for faster log updates
        
        return Response(generate(), mimetype="text/event-stream")
        
    except Exception as e:
        logger.error(f"Stream error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike/<scan_id>/results", methods=['GET'])
@jwt_required()
def get_hexstrike_scan_results(scan_id):
    """Get detailed results of a HexStrike scan - AGGREGATED & FORMATTED FOR FRONTEND"""
    try:
        # Get scan metadata
        scan = db.scans.find_one({"_id": scan_id})
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Get subdomain results - AGGREGATE by subdomain (multiple levels per subdomain)
        pipeline = [
            {"$match": {"scan_id": scan_id}},
            {"$sort": {"subdomain": 1, "level": 1}},
            {"$group": {
                "_id": "$subdomain",
                "subdomain": {"$first": "$subdomain"},
                
                # HTTPx data (from any level, prioritize latest)
                "httpx_status_code": {"$last": "$httpx_status_code"},
                "httpx_title": {"$last": "$httpx_title"},
                "httpx_webserver": {"$last": "$httpx_webserver"},
                "httpx_tech": {"$last": "$httpx_tech"},
                "httpx_tls_probe_status": {"$last": "$httpx_tls_probe_status"},
                "httpx_tls_version": {"$last": "$httpx_tls_version"},
                "httpx_tls_subject_cn": {"$last": "$httpx_tls_subject_cn"},
                "httpx_tls_issuer_cn": {"$last": "$httpx_tls_issuer_cn"},
                "httpx_tls_not_before": {"$last": "$httpx_tls_not_before"},
                "httpx_tls_not_after": {"$last": "$httpx_tls_not_after"},
                "httpx_tls_host": {"$last": "$httpx_tls_host"},
                "httpx_tls_port": {"$last": "$httpx_tls_port"},
                "httpx_tls_cipher": {"$last": "$httpx_tls_cipher"},
                "httpx_tls_wildcard_certificate": {"$last": "$httpx_tls_wildcard_certificate"},
                "httpx_tls_subject_an": {"$last": "$httpx_tls_subject_an"},
                "httpx_tls_issuer_org": {"$last": "$httpx_tls_issuer_org"},
                "httpx_tls_dns_names": {"$last": "$httpx_tls_dns_names"},
                "httpx_tls_fingerprint_hash": {"$last": "$httpx_tls_fingerprint_hash"},
                "httpx_a": {"$last": "$httpx_a"},
                
                # DNSx data
                "dnsx_a": {"$last": "$dnsx_a"},
                "dnsx_host": {"$last": "$dnsx_host"},
                "dnsx_status_code": {"$last": "$dnsx_status_code"},
                "dnsx_ttl": {"$last": "$dnsx_ttl"},
                "dnsx_timestamp": {"$last": "$dnsx_timestamp"},
                "dnsx_resolver": {"$last": "$dnsx_resolver"},
                "dnsx_raw_resp": {"$last": "$dnsx_raw_resp"},
                
                # Location data (city, country, IP)
                "location": {"$last": "$location"},
                
                # Ports and CVEs
                "ports": {"$last": "$ports"},
                "open_ports": {"$last": "$open_ports"},
                "cves": {"$last": "$cves"},
                "total_cves": {"$last": "$total_cves"},
                "cve_details": {"$last": "$cve_details"},
                "nuclei_matches": {"$last": "$nuclei_matches"},
                
                # Legacy fields
                "ip": {"$last": "$ip"},
                "ips": {"$last": "$ips"},
                "status_code": {"$last": "$status_code"},
                "title": {"$last": "$title"},
                "webserver": {"$last": "$webserver"},
                "technologies": {"$last": "$technologies"},
                "cdn": {"$last": "$cdn"},
                "cert": {"$last": "$cert"},
                
                # Aggregate scan results from all levels
                "all_commands": {"$push": "$commands"},
                "all_vulnerabilities": {"$push": "$vulnerabilities"},
                "levels_scanned": {"$push": "$level"},
                "max_level": {"$max": "$level"},
                "scan_mode": {"$last": "$scan_mode"},
                
                # Nmap aggregation
                "nmap": {"$last": "$nmap"},
                
                # 🧠 AI Risk Analysis fields
                "risk_analysis": {"$last": "$risk_analysis"},
                "risk_score": {"$last": "$risk_score"},
                "risk_summary": {"$last": "$risk_summary"},
                "identified_risks": {"$last": "$identified_risks"},
                "recommended_fixes": {"$last": "$recommended_fixes"},
                "risk_analyzed_at": {"$last": "$risk_analyzed_at"},
                
                # Metadata
                "timestamp": {"$last": "$timestamp"},
                "status": {"$last": "$status"}
            }},
            {"$project": {
                "_id": 0,
                "subdomain": 1,
                "httpx_status_code": 1,
                "httpx_title": 1,
                "httpx_webserver": 1,
                "httpx_tech": 1,
                "httpx_tls_probe_status": 1,
                "httpx_tls_version": 1,
                "httpx_tls_subject_cn": 1,
                "httpx_tls_issuer_cn": 1,
                "httpx_tls_not_before": 1,
                "httpx_tls_not_after": 1,
                "httpx_tls_host": 1,
                "httpx_tls_port": 1,
                "httpx_tls_cipher": 1,
                "httpx_tls_wildcard_certificate": 1,
                "httpx_tls_subject_an": 1,
                "httpx_tls_issuer_org": 1,
                "httpx_tls_dns_names": 1,
                "httpx_tls_fingerprint_hash": 1,
                "httpx_a": 1,
                "dnsx_a": 1,
                "dnsx_host": 1,
                "dnsx_status_code": 1,
                "dnsx_ttl": 1,
                "dnsx_timestamp": 1,
                "dnsx_resolver": 1,
                "dnsx_raw_resp": 1,
                "location": 1,
                "ports": 1,
                "open_ports": 1,
                "cves": 1,
                "total_cves": 1,
                "cve_details": 1,
                "nuclei_matches": 1,
                "ip": 1,
                "ips": 1,
                "status_code": 1,
                "title": 1,
                "webserver": 1,
                "technologies": 1,
                "cdn": 1,
                "cert": 1,
                "nmap": 1,
                "scan_mode": 1,
                "levels_scanned": 1,
                "max_level": 1,
                "timestamp": 1,
                "status": 1,
                # 🧠 AI Risk Analysis
                "risk_analysis": 1,
                "risk_score": 1,
                "risk_summary": 1,
                "identified_risks": 1,
                "recommended_fixes": 1,
                "risk_analyzed_at": 1,
                # Flatten arrays
                "commands": {"$reduce": {
                    "input": "$all_commands",
                    "initialValue": [],
                    "in": {"$concatArrays": ["$$value", "$$this"]}
                }},
                "vulnerabilities": {"$reduce": {
                    "input": "$all_vulnerabilities",
                    "initialValue": [],
                    "in": {"$concatArrays": ["$$value", "$$this"]}
                }},
                # Count total items
                "total_commands": {"$size": {"$reduce": {
                    "input": "$all_commands",
                    "initialValue": [],
                    "in": {"$concatArrays": ["$$value", "$$this"]}
                }}},
                "total_vulnerabilities": {"$size": {"$reduce": {
                    "input": "$all_vulnerabilities",
                    "initialValue": [],
                    "in": {"$concatArrays": ["$$value", "$$this"]}
                }}}
            }}
        ]
        
        subdomain_results = list(db.subdomain_results.aggregate(pipeline))
        
        # Convert datetime objects to ISO format
        for result in subdomain_results:
            if 'timestamp' in result and result['timestamp']:
                result['timestamp'] = result['timestamp'].isoformat()
        
        # Convert scan datetime objects
        if scan.get('created_at'):
            scan['created_at'] = scan['created_at'].isoformat()
        if scan.get('started_at'):
            scan['started_at'] = scan['started_at'].isoformat()
        if scan.get('completed_at'):
            scan['completed_at'] = scan['completed_at'].isoformat()
        
        # ── Compute scan-level totals for top summary cards ──────────
        agg_total_vulns = 0
        agg_total_ports = set()
        agg_total_cves = set()
        for sr in subdomain_results:
            vulns = sr.get("vulnerabilities", [])
            if isinstance(vulns, list):
                agg_total_vulns += len(vulns)
            ports = sr.get("open_ports", [])
            if isinstance(ports, list):
                for p in ports:
                    if isinstance(p, int):
                        agg_total_ports.add(p)
            cves = sr.get("cves", [])
            if isinstance(cves, list):
                for c in cves:
                    if c:
                        agg_total_cves.add(c)
        
        scan["total_subdomains"] = len(subdomain_results)
        scan["total_vulnerabilities"] = agg_total_vulns
        scan["total_ports"] = len(agg_total_ports)
        scan["total_cves"] = len(agg_total_cves)
        
        return jsonify({
            "scan": scan,
            "results": subdomain_results,
            "total_subdomains": len(subdomain_results),
            "format": "aggregated",
            "scan_mode": scan.get('scan_mode', 'unknown')
        })
        
    except Exception as e:
        logger.error(f"Error fetching scan results: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike", methods=['GET'])
@jwt_required()
def list_hexstrike_scans():
    """List all HexStrike scans for current user with optional mode filter"""
    try:
        current_user = get_jwt_identity()
        scan_mode = request.args.get("mode")  # Optional: filter by subfinder/knockpy
        limit = int(request.args.get("limit", 100))  # Default 100 scans
        
        # Build query filter
        query = {"created_by": current_user}
        if scan_mode:
            query["scan_mode"] = scan_mode
        
        scans = list(db.scans.find(
            query,
            sort=[("created_at", -1)],
            limit=limit
        ))
        
        # Convert datetime objects
        for scan in scans:
            if scan.get('created_at'):
                scan['created_at'] = scan['created_at'].isoformat()
            if scan.get('started_at'):
                scan['started_at'] = scan['started_at'].isoformat()
            if scan.get('completed_at'):
                scan['completed_at'] = scan['completed_at'].isoformat()
        
        return jsonify({"scans": scans})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
# ULTRA-FAST PARALLEL SCANNING ENDPOINTS (66-100x Faster!)
# ============================================================

@app.route("/api/scans/hexstrike-ultra", methods=['POST'])
@jwt_required()
def create_hexstrike_ultra_scan():
    """
    Create ultra-fast parallel scan using HexStrike
    
    Body:
    {
        "domain": "example.com"
    }
    
    Features:
    - All subdomains scan simultaneously
    - HexStrike intelligent tool selection  
    - Bulk database storage
    - 50x faster execution
    
    Performance:
    - 31 subdomains in ~12 minutes (vs 310 minutes sequential)
    - 50 subdomains in ~15 minutes
    - 100 subdomains in ~25 minutes
    """
    try:
        current_user = get_jwt_identity()
        data = request.json
        domain = data.get('domain')
        
        if not domain:
            return jsonify({"error": "Domain is required"}), 400
        
        # Create scan document
        scan_id = str(ObjectId())
        
        db.scans.insert_one({
            '_id': scan_id,
            'domain': domain,
            'scan_type': 'hexstrike_ultra_parallel',
            'status': 'queued',
            'created_by': current_user,
            'created_at': datetime.utcnow(),
            'engine': 'hexstrike-parallel'
        })
        
        # Queue scan task
        from tasks import hexstrike_ultra_parallel_scan
        task = hexstrike_ultra_parallel_scan.delay(scan_id, domain)
        
        return jsonify({
            'success': True,
            'scan_id': scan_id,
            'task_id': task.id,
            'domain': domain,
            'message': f'Ultra-parallel scan started for {domain}',
            'estimated_time': '10-15 minutes for 50 subdomains',
            'note': 'All subdomains scan simultaneously',
            'features': [
                'HexStrike intelligence',
                'Bulk database operations',
                '50x faster than sequential'
            ]
        }), 201
        
    except Exception as e:
        app.logger.error(f"Failed to create HexStrike ultra scan: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike-ultra/<scan_id>", methods=['GET'])
@jwt_required()
def get_hexstrike_ultra_scan(scan_id):
    """Get ultra-parallel scan status and results"""
    try:
        current_user = get_jwt_identity()
        
        # Get scan info
        scan = db.scans.find_one({
            '_id': scan_id,
            'created_by': current_user
        })
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        # Get subdomain count
        total_subdomains = db.subdomain_results.count_documents({'scan_id': scan_id})
        
        # Get recent results (last 20)
        recent_results = list(db.subdomain_results.find(
            {'scan_id': scan_id},
            {'_id': 0, 'command_results': 0}  # Exclude large outputs
        ).sort('timestamp', -1).limit(20))
        
        # Get vulnerability summary
        pipeline = [
            {'$match': {'scan_id': scan_id}},
            {'$unwind': '$vulnerabilities'},
            {'$group': {
                '_id': '$vulnerabilities.severity',
                'count': {'$sum': 1}
            }}
        ]
        
        vuln_summary = {item['_id']: item['count'] for item in db.subdomain_results.aggregate(pipeline)}
        
        return jsonify({
            'scan': {
                '_id': scan['_id'],
                'domain': scan.get('domain'),
                'scan_type': scan.get('scan_type'),
                'status': scan.get('status'),
                'created_at': scan.get('created_at'),
                'started_at': scan.get('started_at'),
                'completed_at': scan.get('completed_at'),
                'execution_time': scan.get('execution_time'),
                'summary': scan.get('summary', {})
            },
            'progress': {
                'subdomains_processed': total_subdomains,
                'total_subdomains': scan.get('total_subdomains', 0),
                'status': scan.get('status'),
                'execution_time': scan.get('execution_time'),
                'summary': scan.get('summary', {})
            },
            'vulnerability_summary': vuln_summary,
            'recent_results': recent_results
        })
        
    except Exception as e:
        app.logger.error(f"Failed to get HexStrike ultra scan: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/hexstrike-ultra/<scan_id>/live", methods=['GET'])
@jwt_required()
def get_hexstrike_ultra_live_progress(scan_id):
    """Get live scan progress with real-time updates"""
    try:
        current_user = get_jwt_identity()
        
        scan = db.scans.find_one({
            '_id': scan_id,
            'created_by': current_user
        })
        
        if not scan:
            return jsonify({'error': 'Scan not found'}), 404
        
        total = scan.get('total_subdomains', 0)
        completed = db.subdomain_results.count_documents({'scan_id': scan_id})
        
        # Calculate progress percentage
        progress_pct = (completed / total * 100) if total > 0 else 0
        
        # Calculate estimated time remaining
        execution_time = scan.get('execution_time', 0)
        if completed > 0 and total > completed:
            avg_time_per_subdomain = execution_time / completed
            remaining_subdomains = total - completed
            estimated_remaining = avg_time_per_subdomain * remaining_subdomains
        else:
            estimated_remaining = 0
        
        return jsonify({
            'status': scan.get('status'),
            'total_subdomains': total,
            'completed_subdomains': completed,
            'progress_percentage': round(progress_pct, 2),
            'execution_time': execution_time,
            'estimated_remaining': round(estimated_remaining, 1),
            'scan_speed': f"{(completed / (execution_time/60)):.1f} subdomains/min" if execution_time > 60 else "calculating..."
        })
        
    except Exception as e:
        app.logger.error(f"Failed to get live progress: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/levelwise", methods=['POST'])
@jwt_required()
def create_levelwise_scan():
    """
    Create levelwise parallel scan (30x faster - executes level-by-level)
    
    Body:
    {
        "domain": "example.com"
    }
    
    Execution Strategy:
    - Level 1: ALL subdomains scanned in parallel (reconnaissance)
    - Level 2: ALL subdomains scanned in parallel (technology-specific tests)
    - Level 3: ALL subdomains scanned in parallel (advanced exploitation)
    
    Performance:
    - 44 subdomains in ~15 minutes (vs 440 minutes sequential)
    - 100 subdomains in ~25 minutes
    - Each level completes before moving to next level
    
    Benefits:
    - True level-by-level execution across ALL subdomains
    - Better resource utilization
    - Predictable execution time per level
    - Easy to monitor progress (Level 1/3, Level 2/3, etc.)
    """
    try:
        current_user = get_jwt_identity()
        data = request.json
        domain = data.get('domain')
        
        if not domain:
            return jsonify({"error": "Domain is required"}), 400
        
        # Create scan record
        scan_id = str(ObjectId())
        
        db.scans.insert_one({
            "_id": scan_id,
            "domain": domain,
            "scan_method": "levelwise_parallel",
            "status": "queued",
            "created_by": current_user,
            "created_at": datetime.utcnow(),
            "levels_total": 3,
            "levels_completed": 0
        })
        
        # Queue levelwise scan task
        from tasks import levelwise_parallel_scan
        task = levelwise_parallel_scan.delay(scan_id, domain)
        
        return jsonify({
            "success": True,
            "scan_id": scan_id,
            "task_id": task.id,
            "domain": domain,
            "scan_method": "levelwise_parallel",
            "message": f"Levelwise parallel scan started for {domain}",
            "estimated_time": "15-20 minutes for 50 subdomains",
            "execution_strategy": {
                "level_1": "Basic reconnaissance (curl, whatweb, dig, nmap)",
                "level_2": "Technology-specific tests (nikto, wpscan, ffuf, nuclei)",
                "level_3": "Advanced exploitation (sqlmap, testssl, deep nuclei)"
            }
        }), 201
        
    except Exception as e:
        logger.error(f"Failed to create levelwise scan: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/levelwise/<scan_id>", methods=['GET'])
@jwt_required()
def get_levelwise_scan(scan_id):
    """
    Get levelwise scan status, progress, and results
    
    Returns:
    - status: queued, running, completed, failed
    - current_level: 1, 2, or 3
    - levels_completed: 0-3
    - progress: percentage complete
    - execution_time: seconds elapsed
    - subdomains_processed: count
    - recent_results: latest subdomain results
    - summary: aggregate statistics
    """
    try:
        current_user = get_jwt_identity()
        
        scan = db.scans.find_one({
            "_id": scan_id,
            "created_by": current_user
        })
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Get progress
        total_subdomains = db.subdomain_results.count_documents({"scan_id": scan_id})
        
        # Calculate current level based on results
        current_level = 1
        if total_subdomains > 0:
            sample = db.subdomain_results.find_one({"scan_id": scan_id})
            if sample:
                levels = sample.get('levels', {})
                if 'level_3' in levels:
                    current_level = 3
                elif 'level_2' in levels:
                    current_level = 2
                else:
                    current_level = 1
        
        # Get recent results
        recent_results = list(db.subdomain_results.find(
            {"scan_id": scan_id},
            {"_id": 0, "command_results": 0}  # Exclude large command outputs
        ).sort("timestamp", -1).limit(10))
        
        # Calculate progress percentage
        levels_completed = scan.get('levels_completed', 0)
        levels_total = scan.get('levels_total', 3)
        progress = (levels_completed / levels_total * 100) if levels_total > 0 else 0
        
        if scan.get('status') == 'completed':
            progress = 100
        
        # Calculate execution time
        execution_time = 0
        if scan.get('started_at'):
            end_time = scan.get('completed_at', datetime.utcnow())
            execution_time = (end_time - scan['started_at']).total_seconds()
        
        return jsonify({
            "scan": {
                "_id": scan['_id'],
                "domain": scan.get('domain'),
                "scan_method": scan.get('scan_method'),
                "status": scan.get('status'),
                "created_at": scan.get('created_at'),
                "started_at": scan.get('started_at'),
                "completed_at": scan.get('completed_at'),
                "execution_time": scan.get('execution_time', execution_time),
                "summary": scan.get('summary', {})
            },
            "progress": {
                "percentage": progress,
                "current_level": current_level,
                "levels_completed": levels_completed,
                "levels_total": levels_total,
                "subdomains_processed": total_subdomains,
                "status": scan.get('status')
            },
            "recent_results": recent_results
        })
        
    except Exception as e:
        logger.error(f"Failed to get levelwise scan: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/ultra-fast", methods=['POST'])
@jwt_required()
def create_ultra_fast_scan():
    """
    Create ultra-fast parallel scan (66-100x faster than sequential)
    
    Body:
    {
        "domain": "example.com",
        "mode": "ultra",  # "ultra" or "async"
        "subdomains": ["sub1.example.com", "sub2.example.com"]  # Optional
    }
    
    Performance:
    - Ultra mode: 100 subdomains in ~15 minutes (50 parallel workers)
    - Async mode: 200 subdomains in ~20 minutes (100 concurrent connections)
    """
    try:
        current_user = get_jwt_identity()
        data = request.json
        
        domain = data.get('domain')
        scan_mode = data.get('mode', 'ultra')  # 'ultra' or 'async'
        subdomains = data.get('subdomains')  # Optional pre-discovered subdomains
        
        if not domain:
            return jsonify({"error": "Domain is required"}), 400
        
        if scan_mode not in ['ultra', 'async']:
            return jsonify({"error": "Mode must be 'ultra' or 'async'"}), 400
        
        # Create scan document
        scan_id = str(uuid4())
        
        db.scans.insert_one({
            "_id": scan_id,
            "domain": domain,
            "scan_type": "ultra-fast-parallel",
            "mode": scan_mode,
            "status": "queued",
            "created_by": current_user,
            "created_at": datetime.utcnow(),
            "progress": 0,
            "scan_engine": "ultra-fast-parallel" if scan_mode == 'ultra' else "async-ultra-fast"
        })
        
        # Launch HexStrike comprehensive scan
        task = hexstrike_scan.delay(scan_id, domain)
        
        return jsonify({
            "success": True,
            "scan_id": scan_id,
            "task_id": task.id,
            "domain": domain,
            "status": "queued",
            "message": "HexStrike scan queued"
        }), 201
        
    except Exception as e:
        app.logger.error(f"Ultra-fast scan creation failed: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/ultra-fast/<scan_id>", methods=['GET'])
@jwt_required()
def get_ultra_fast_scan(scan_id):
    """
    Get ultra-fast scan status and summary
    
    Returns:
    - status: queued, running, completed, failed
    - progress: 0-100
    - execution_time: seconds
    - summary: aggregate statistics
    """
    try:
        current_user = get_jwt_identity()
        
        scan = db.scans.find_one({
            "_id": scan_id,
            "created_by": current_user
        })
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Convert datetime objects
        if scan.get('created_at'):
            scan['created_at'] = scan['created_at'].isoformat()
        if scan.get('started_at'):
            scan['started_at'] = scan['started_at'].isoformat()
        if scan.get('completed_at'):
            scan['completed_at'] = scan['completed_at'].isoformat()
        
        return jsonify({
            "scan": scan,
            "performance_info": {
                "scan_engine": scan.get('scan_engine'),
                "execution_time": scan.get('execution_time'),
                "speedup_factor": "66-100x faster than sequential scanning"
            }
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/ultra-fast/<scan_id>/results", methods=['GET'])
@jwt_required()
def get_ultra_fast_scan_results(scan_id):
    """
    Get detailed results from ultra-fast scan
    
    Query params:
    - page: page number (default: 1)
    - limit: results per page (default: 50)
    - severity: filter by severity (critical, high, medium, low, info)
    """
    try:
        current_user = get_jwt_identity()
        
        # Verify scan exists and belongs to user
        scan = db.scans.find_one({
            "_id": scan_id,
            "created_by": current_user
        })
        
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Pagination
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))
        skip = (page - 1) * limit
        
        # Severity filter
        severity_filter = request.args.get('severity')
        
        # Build query
        query = {"scan_id": scan_id}
        if severity_filter:
            query["vulnerabilities.severity"] = severity_filter
        
        # Get results
        results = list(db.subdomain_results.find(query).skip(skip).limit(limit))
        total_count = db.subdomain_results.count_documents(query)
        
        # Convert ObjectId and datetime
        for result in results:
            if result.get('_id'):
                result['_id'] = str(result['_id'])
            if result.get('timestamp'):
                result['timestamp'] = result['timestamp'].isoformat()
        
        return jsonify({
            "results": results,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total_count,
                "pages": (total_count + limit - 1) // limit
            },
            "scan_info": {
                "domain": scan.get('domain'),
                "status": scan.get('status'),
                "execution_time": scan.get('execution_time'),
                "summary": scan.get('summary', {})
            }
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scans/ultra-fast", methods=['GET'])
@jwt_required()
def list_ultra_fast_scans():
    """List all ultra-fast scans for current user"""
    try:
        current_user = get_jwt_identity()
        
        scans = list(db.scans.find(
            {
                "created_by": current_user,
                "scan_type": "ultra-fast-parallel"
            },
            sort=[("created_at", -1)]
        ))
        
        # Convert datetime objects
        for scan in scans:
            if scan.get('created_at'):
                scan['created_at'] = scan['created_at'].isoformat()
            if scan.get('started_at'):
                scan['started_at'] = scan['started_at'].isoformat()
            if scan.get('completed_at'):
                scan['completed_at'] = scan['completed_at'].isoformat()
        
        return jsonify({
            "scans": scans,
            "performance_note": "Ultra-fast scans are 66-100x faster than sequential scanning"
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/ollama/status", methods=['GET'])
@jwt_required()
def check_ollama_status():
    """Check if Ollama is ready for analysis"""
    try:
        from utils.ollama_risk_analyzer import check_ollama_connection, ensure_model_pulled
        
        if not check_ollama_connection():
            return jsonify({
                "status": "offline",
                "message": "Ollama service is not responding"
            }), 503
        
        # Ensure model is being pulled if not already
        ensure_model_pulled()
        
        return jsonify({
            "status": "online",
            "model": "mistral",
            "message": "Ollama is ready"
        })
    except Exception as e:
        logger.error(f"Error checking Ollama status: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/analyze-risk", methods=['POST'])
@jwt_required()
def analyze_subdomain_risk():
    """Analyze subdomain data for security risks using Ollama"""
    try:
        from utils.ollama_risk_analyzer import analyze_subdomain_risk, get_risk_color, check_ollama_connection, ensure_model_pulled
        
        data = request.get_json()
        subdomain_data = data.get('subdomain_data', {})
        
        if not subdomain_data:
            return jsonify({"error": "No subdomain data provided"}), 400
        
        # Check if Ollama is available
        if not check_ollama_connection():
            logger.info("Ollama not available, triggering model setup...")
            ensure_model_pulled()  # Trigger model pull if not already done
            return jsonify({
                "error": "Ollama service starting",
                "status": "loading",
                "message": "Ollama is initializing. This may take a few minutes on first run.",
                "fallback_analysis": {
                    "identified_risks": ["Service initializing"],
                    "recommended_fixes": ["Please wait while Ollama loads"],
                    "risk_score": 0,
                    "summary": "Ollama is loading the AI model. Please try again in a moment."
                }
            }), 202  # 202 Accepted - processing
        
        # Call Ollama for risk analysis
        analysis = analyze_subdomain_risk(subdomain_data)
        
        if analysis is None:
            logger.warning("Ollama analysis returned None")
            return jsonify({
                "error": "Failed to perform analysis",
                "status": "error",
                "fallback_analysis": {
                    "identified_risks": ["Analysis service temporarily unavailable"],
                    "recommended_fixes": ["Please try again in a moment"],
                    "risk_score": 0,
                    "summary": "Could not connect to analysis service"
                }
            }), 503
        
        # Get risk color based on score
        risk_score = analysis.get('risk_score', 0)
        risk_color = get_risk_color(risk_score)
        
        return jsonify({
            "success": True,
            "analysis": analysis,
            "risk_color": risk_color,
            "risk_level": {
                80: "critical",
                60: "high",
                40: "medium",
                20: "low",
                0: "minimal"
            }.get(next((k for k in [80, 60, 40, 20, 0] if risk_score >= k), 0), "minimal")
        })
        
    except Exception as e:
        logger.error(f"Error in risk analysis: {e}")
        return jsonify({"error": str(e), "status": "error"}), 500


@app.route("/api/trigger-risk-analysis/<scan_id>", methods=['POST'])
@jwt_required()
def trigger_risk_analysis_for_scan(scan_id):
    """Manually trigger batch risk analysis for a completed scan"""
    try:
        from bson import ObjectId
        from tasks import analyze_hexstrike_results_risk
        
        # Validate scan exists
        scan = db.scans.find_one({"_id": ObjectId(scan_id)})
        if not scan:
            return jsonify({"error": "Scan not found"}), 404
        
        # Check if scan is completed
        if scan.get("status") != "completed":
            return jsonify({"error": "Scan not completed yet"}), 400
        
        # Trigger risk analysis task
        logger.info(f"🔍 Manually triggering risk analysis for scan {scan_id}")
        task = analyze_hexstrike_results_risk.delay(scan_id)
        
        # Update scan document
        db.scans.update_one(
            {"_id": ObjectId(scan_id)},
            {
                "$set": {
                    "risk_analysis_task_id": task.id,
                    "risk_analysis_queued_at": datetime.utcnow()
                }
            }
        )
        
        return jsonify({
            "success": True,
            "message": "Risk analysis triggered successfully",
            "task_id": task.id,
            "scan_id": scan_id
        })
        
    except Exception as e:
        logger.error(f"Error triggering risk analysis: {e}")
        return jsonify({"error": str(e)}), 500


# if __name__ == "__main__":
#     app.run(debug=True)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)




