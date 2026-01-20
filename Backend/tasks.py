from celery import Celery
from pymongo import MongoClient
from utils.scanner_task_runner import run_scan_once
from celery.schedules import crontab
from celery import Celery
from pymongo import MongoClient
from utils.scanner_task_runner import run_scan_once
from celery.schedules import crontab
import os
from dotenv import load_dotenv

# Load dotenv for local development
load_dotenv()

# Celery broker can be configured via env; default to a redis service hostname
broker_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
result_backend = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
app = Celery("scanner_tasks", broker=broker_url, backend=result_backend)
app.conf.timezone = os.getenv('TZ', 'Asia/Kolkata')

# MongoDB connection - prefer env value, otherwise use docker `mongo` host
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client["subdomain_scanner"]
collection = db["scan_results_subfinder"]

@app.task(name="periodic_subdomain_scan")
def periodic_subdomain_scan(domain=None):
    """
    Scan a domain for subdomains. 
    If domain is not provided, uses AUTO_SCAN_DOMAIN from environment.
    """
    if not domain:
        domain = os.getenv('AUTO_SCAN_DOMAIN', 'iitm.ac.in')
    return run_scan_once(domain, collection)


# Scheduled scan configuration - Change timing here
app.conf.beat_schedule = {
    'run-auto-scan-daily': {
        'task': 'periodic_subdomain_scan',
        'schedule': crontab(minute=0, hour=9),  # 9:00 AM IST - Change as needed
        # Examples:
        # Every 6 hours: crontab(minute=0, hour='*/6')
        # Twice daily: Add another entry with different time
        # Weekdays only: crontab(minute=0, hour=9, day_of_week='1-5')
    }
}

