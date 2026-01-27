
from dotenv import load_dotenv
import os
import bcrypt

# Load environment early so modules importing at file-level read values correctly
load_dotenv()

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
from ffuf import run_ffuf_scan,get_good_wordlists
from utils.subfinder import run_subfinder_dnsx_httpx_stream
from datetime import datetime, timedelta
from zap import run_single_zap_scan
from llm.cohere_cve_lookup import generate_scan_comparison_report
import os
import time
from utils.subfinder_enrich import run_subfinder_and_enrich  # New helper import
from uuid import uuid4
from pymongo import MongoClient
from utils.knockpy_runner import run_knockpy_and_enhance_streaming
from nmap import run_single_nmap_scan
from models import User
from dotenv import load_dotenv
from utils.subfinder_runner import run_subfinder_and_enhance_streaming  # Updated import
from utils.comprehensive_scanner import run_comprehensive_scan_streaming  # New comprehensive scanner
load_dotenv()
from bson.son import SON
from tasks import periodic_subdomain_scan  # Import Celery task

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


@app.route("/recent-scan-json")
@jwt_required()
def recent_scan_json():
    """Get complete JSON data of recent scans with all details"""
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    scan_type = request.args.get("scan_type", "subfinder")
    limit = int(request.args.get("limit", 1))  # Default to latest scan
    
    # Choose collection based on scan type
    target_collection = collection_subfinder if scan_type == "subfinder" else collection
    
    # Get latest scan_id(s)
    pipeline = [
        {"$match": {"scan_id": {"$exists": True}}},
        {"$group": {
            "_id": "$scan_id",
            "scanned_at": {"$first": "$scanned_at"},
            "count": {"$sum": 1}
        }},
        {"$sort": {"scanned_at": -1}},
        {"$limit": limit}
    ]
    
    recent_scans = list(target_collection.aggregate(pipeline))
    
    if not recent_scans:
        return jsonify({"error": "No scans found"}), 404
    
    # Get full data for each scan
    result = []
    for scan in recent_scans:
        scan_id = scan["_id"]
        scan_data = list(target_collection.find(
            {"scan_id": scan_id},
            {"_id": 0}  # Exclude MongoDB _id
        ))
        
        result.append({
            "scan_id": scan_id,
            "scan_type": scan_type,
            "scanned_at": scan["scanned_at"],
            "total_records": scan["count"],
            "data": scan_data
        })
    
    return jsonify(result)


@app.route("/scan-diff-analysis")
@jwt_required()
def scan_diff_analysis():
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    # Show all scans regardless of organization
    # Step 1: Get the latest two scans with aggregation similar to scan-trends
    pipeline = [
        {
            "$match": {
                "scan_id": {"$exists": True}
            }
        },
        {
            "$addFields": {
                "scanned_at_date": { "$toDate": "$scanned_at" }
            }
        },
        {
            "$group": {
                "_id": "$scan_id",
                "scanned_at_clean": {
                    "$first": {
                        "$dateToString": {
                            "format": "%Y-%m-%dT%H:%M:%S",
                            "date": "$scanned_at_date",
                            "timezone": "Asia/Kolkata"
                        }
                    }
                },
                "latest_doc": { "$first": "$$ROOT" },  # keep full doc for LLM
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
            "$sort": { "scanned_at_clean": -1 }
        },
        {
            "$limit": 2
        }
    ]

    grouped_scans = list(collection_subfinder.aggregate(pipeline))
    if len(grouped_scans) < 2:
        return jsonify({"error": "Not enough scans to analyze"}), 400

    latest_group = grouped_scans[0]
    previous_group = grouped_scans[1]

    # Extract full docs for LLM
    latest_scan = latest_group["latest_doc"]
    previous_scan = previous_group["latest_doc"]

    # Call Cohere LLM for comparison (pass organization from user object)
    try:
        analysis = generate_scan_comparison_report(previous_scan, latest_scan, user.organization)
    except RuntimeError as e:
        return jsonify({"error": "LLM analysis failed", "details": str(e)}), 500

    return jsonify({
        "latest_scan": {
            "scan_id": latest_group["_id"],
            "scanned_at_clean": latest_group["scanned_at_clean"],
            "subdomains": latest_group["subdomains"],
            "vulnerabilities": latest_group["vulnerabilities"]
        },
        "previous_scan": {
            "scan_id": previous_group["_id"],
            "scanned_at_clean": previous_group["scanned_at_clean"],
            "subdomains": previous_group["subdomains"],
            "vulnerabilities": previous_group["vulnerabilities"]
        },
        "analysis": analysis
    })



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
                'details': str(e),
                'user': user.to_dict()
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
            # ✅ Use the new comprehensive scanner instead of old subfinder.py
            scan = run_comprehensive_scan_streaming(domain, collection_subfinder)

            while True:
                try:
                    message = next(scan)
                    # Already SSE formatted from comprehensive scanner
                    yield message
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

    # âœ… Extract ports from nested nmap field
    open_ports = doc.get("nmap", {}).get("open_ports", [])

    return jsonify({"open_ports": open_ports}), 200

@app.route('/api/getFfuf_subfinder', methods=['GET'])
def get_ffuf():
    domain = request.args.get('subdomain')

    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    # Find document with this domain
    doc = collection_subfinder.find_one({"subdomain": domain})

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

    # Find document with this domain
    doc = collection_subfinder.find_one({"subdomain": domain})

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # âœ… Extract ports from nested nmap field
    open_ports = doc.get("nmap", {}).get("open_ports", [])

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


@app.route('/api/scan_subdomain', methods=['POST'])
def scan_subdomain():
    data = request.json
    if not data or 'subdomain' not in data:
        return jsonify({"error": "Missing 'subdomain' in request body."}), 400

    subdomain = data['subdomain']
    entry = collection.find_one({"domain": subdomain})
    if not entry:
        return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

    nmap_result = run_single_nmap_scan(subdomain)

    collection.update_one(
        {"_id": entry["_id"]},
        {"$set": {"nmap": nmap_result}}
    )

    return jsonify({ "subdomain": subdomain, "nmap": nmap_result })

@app.route('/api/scan_subdomain_subfinder', methods=['POST'])
def scan_subdomain_subfinder():
    data = request.json
    if not data or 'subdomain' not in data:
        return jsonify({"error": "Missing 'subdomain' in request body."}), 400

    subdomain = data['subdomain']
    entry = collection_subfinder.find_one({"subdomain": subdomain})
    if not entry:
        return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

    nmap_result = run_single_nmap_scan(subdomain)

    collection_subfinder.update_one(
        {"_id": entry["_id"]},
        {"$set": {"nmap": nmap_result}}
    )

    return jsonify({ "subdomain": subdomain, "nmap": nmap_result })

@app.route('/api/scan_subdomain_zap', methods=['POST'])
def scan_subdomain_zap():
    data = request.json
    if not data or 'subdomain' not in data:
        return jsonify({"error": "Missing 'subdomain' in request body."}), 400

    subdomain = data['subdomain']
    entry = collection.find_one({"domain": subdomain})
    if not entry:
        return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

    zap_result = run_single_zap_scan(subdomain)

    collection.update_one(
        {"_id": entry["_id"]},
        {"$set": {"zap": zap_result}}
    )

    return jsonify({ "subdomain": subdomain, "zap": zap_result })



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
        
        yield ": connected\n\n"  # immediate connection ping
        last_sent = time.time()

        # Start the actual scan generator
        scan = run_knockpy_and_enhance_streaming(
            domain,
            collection,
            MXTOOLBOX_API_KEY,
            DNSDUMPSTER_API_KEY,
            scan_id
        )

        while True:
            try:
                # Try to get next real result
                message = next(scan)
                yield f"data: {message}\n\n"
                last_sent = time.time()

            except StopIteration:
                # âœ… End of scan: send a final done marker
                yield 'data: {"type":"done","message":"Scan complete"}\n\n'
                break

            except Exception as e:
                # âœ… If scan crashes: send error
                yield f'data: {{"type":"error","message":"{str(e)}"}}\n\n'
                break

            # âœ… Heartbeat: if no data in 10s, send comment
            if time.time() - last_sent > 10:
                yield ": keep-alive\n\n"
                last_sent = time.time()

            # âœ… Small sleep avoids busy loop
            time.sleep(1)

    # âœ… 4. Return properly as SSE response
    return Response(generate(), mimetype="text/event-stream")

@app.route('/api/scan_ffuf', methods=['POST'])
def scan_ffuf():
    data = request.json
    if not data or 'subdomain' not in data:
        return jsonify({"error": "Missing 'subdomain' in request body."}), 400

    subdomain = data['subdomain'].strip()
    entry = collection_subfinder.find_one({"subdomain": subdomain})
    if not entry:
        return jsonify({"error": f"Subdomain '{subdomain}' not found in database."}), 404

    wordlists = get_good_wordlists()
    wordlist_dict = {name: path for path, name in wordlists}
    default_wordlist_path = wordlists[0][0] if wordlists else None

    wordlist_name = data.get('wordlist')
    wordlist_path = wordlist_dict.get(wordlist_name) if wordlist_name else default_wordlist_path

    if not wordlist_path:
        return jsonify({"error": "No valid wordlist found or selected."}), 400

    result = run_ffuf_scan(subdomain, wordlist_path)

    if not result['success']:
        return jsonify(result), 500

    collection_subfinder.update_one(
        {"_id": ObjectId(entry["_id"])},
        {"$set": {
            "ffuf": {
                "url": result["url"],
                "wordlist": wordlist_name or wordlist_path.split("/")[-1],
                "results": result["results"]
            }
        }}
    )

    return jsonify({
        "subdomain": subdomain,
        "ffuf": {
            "url": result["url"],
            "wordlist": wordlist_name or wordlist_path.split("/")[-1],
            "results": result["results"]
        }
    })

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
    
    # Queue the task in Celery
    task = periodic_subdomain_scan.delay(domain)
    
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
    task = AsyncResult(task_id, app=periodic_subdomain_scan.app)
    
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
    New comprehensive scanner endpoint using all tools:
    Subfinder -> DNSx -> HTTPx -> Nuclei pipeline
    Automatically downloads tools if missing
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
            # Use the new comprehensive scanner
            scan = run_comprehensive_scan_streaming(domain, collection_subfinder)

            while True:
                try:
                    message = next(scan)
                    yield message  # Already SSE formatted
                    last_sent = time.time()

                except StopIteration:
                    yield 'data: {"type":"done","message":"Scan complete!"}\n\n'
                    break

                except Exception as e:
                    import traceback
                    error_detail = traceback.format_exc()
                    print(f"❌ Scan error: {error_detail}")
                    yield f'data: {{"type":"error","message":"Error: {str(e)}"}}\n\n'
                    break

                # Keep-alive every 10 seconds
                if time.time() - last_sent > 10:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            print(f"❌ Pipeline error: {error_detail}")
            yield f'data: {{"type":"error","message":"Failed to start: {str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


# if __name__ == "__main__":
#     app.run(debug=True)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)




