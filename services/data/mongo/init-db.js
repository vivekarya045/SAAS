// MongoDB initialization script for Cystar Vulnerability Scanner
// Creates indexes and collections on first startup

db = db.getSiblingDB('subdomain_scanner');

// ── Users collection ───────────────────────────────────────────────
db.createCollection('users');
db.users.createIndex({ "email": 1 }, { unique: true });
db.users.createIndex({ "is_verified": 1 });

// ── Assets collection ──────────────────────────────────────────────
db.createCollection('assets');
db.assets.createIndex({ "user_id": 1 });
db.assets.createIndex({ "domain": 1 });
db.assets.createIndex({ "created_at": -1 });

// ── Scans collection ───────────────────────────────────────────────
db.createCollection('scans');
db.scans.createIndex({ "user_id": 1, "created_at": -1 });
db.scans.createIndex({ "status": 1 });
db.scans.createIndex({ "domain": 1 });
db.scans.createIndex({ "scan_type": 1 });

// ── Scan Results ───────────────────────────────────────────────────
db.createCollection('scan_results');
db.scan_results.createIndex({ "scan_id": 1 });
db.scan_results.createIndex({ "domain": 1 });
db.scan_results.createIndex({ "created_at": -1 });

// ── Subdomain Results ──────────────────────────────────────────────
db.createCollection('subdomain_results');
db.subdomain_results.createIndex({ "scan_id": 1 });
db.subdomain_results.createIndex({ "subdomain": 1 });
db.subdomain_results.createIndex({ "risk_analysis.risk_score": -1 });

// ── Subfinder Results ──────────────────────────────────────────────
db.createCollection('scan_results_subfinder');
db.scan_results_subfinder.createIndex({ "scan_id": 1 });
db.scan_results_subfinder.createIndex({ "domain": 1 });

print('✅ Cystar DB initialized with collections and indexes');
