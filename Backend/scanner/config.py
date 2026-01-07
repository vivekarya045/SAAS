import os
from dotenv import load_dotenv

# Load .env if present for local development
load_dotenv()

# Use environment variable if provided; default to docker `mongo` service
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
DB_NAME = os.getenv('DB_NAME', 'vuln_assessment')
COLLECTION_NAME = os.getenv('COLLECTION_NAME', 'subdomain_scans')
# MONGO_URI = "mongodb://localhost:27017/"
# DB_NAME = "vuln_assessment"
# COLLECTION_NAME = "subdomain_scans"
