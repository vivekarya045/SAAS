"""
Celery task proxies — sends tasks to the processing/orchestration worker.
The actual task logic runs in services/processing/tasks.py.
"""

import os
from celery import Celery

celery_broker_url = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")

celery_app = Celery(
    "hexstrike_tasks",
    broker=celery_broker_url,
    backend=celery_broker_url,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
)


@celery_app.task(name="hexstrike_scan")
def hexstrike_scan(scan_id: str, domain: str):
    """Stub — executed remotely by the Celery worker in the processing service."""
    pass


@celery_app.task(name="levelwise_parallel_scan")
def levelwise_parallel_scan(scan_id: str, domain: str):
    """Stub — executed remotely by the Celery worker in the processing service."""
    pass


@celery_app.task(name="hexstrike_ultra_parallel_scan")
def hexstrike_ultra_parallel_scan(scan_id: str, domain: str):
    """Stub — executed remotely by the Celery worker in the processing service."""
    pass
