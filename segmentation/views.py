#import uuid
from datetime import datetime
import uuid

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import SegmentationJob
from .tasks import run_segmentation_job  # Celery task

# ---------------------------------------
# Health Check
# ---------------------------------------
@api_view(["GET"])
def health_check(request):
    """Simple health check endpoint"""
    return Response({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    })


# ---------------------------------------
# Segment Customers (Async)
# ---------------------------------------
@api_view(["POST"])
def segment_customers(request):
    """Upload a customer file and queue background segmentation"""

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST)

    if not file.name.endswith((".csv", ".xlsx", ".xls")):
        return Response({"error": "Only CSV or Excel files allowed"}, status=status.HTTP_400_BAD_REQUEST)

    # 1️⃣ Create job in DB (queued)
    job = SegmentationJob.objects.create(
        user=request.user if request.user.is_authenticated else None,
        job_id=str(uuid.uuid4()),
        filename=file.name,
        status="queued",
        progress=0,
        results=[],
        preview=[]
    )

    # 2️⃣ Read file bytes for Celery task
    file_bytes = file.read()

    # 3️⃣ Queue Celery task (background processing)
    run_segmentation_job.delay(job.job_id, file_bytes, file.name)

    # 4️⃣ Return job info immediately
    return Response({
        "job_id": job.job_id,
        "message": "File uploaded successfully. Segmentation is running in the background.",
        "status": job.status,
        "progress": job.progress
    })


# ---------------------------------------
# Get Job Report (status + preview + results)
# ---------------------------------------
@api_view(["GET"])
def get_report(request, job_id):
    """Return job status, progress, preview (first 10 rows), and optionally small full results"""

    job = get_object_or_404(SegmentationJob, job_id=job_id)

    # Capture email if provided
    email = request.GET.get("email")
    if email and not job.email_captured:
        job.email = email
        job.email_captured = True
        job.captured_at = datetime.now()
        job.save()

    # Ensure preview is always a list (up to 10 rows)
    preview_rows = getattr(job, "preview", [])[:10] if hasattr(job, "preview") else []

    # Only send full results if small (<100 rows), otherwise frontend can fetch incrementally
    full_results = job.results if len(job.results or []) <= 100 else None

    return Response({
        "success": True,
        "preview": preview_rows,
        "results": full_results,
        "status": job.status,
        "progress": job.progress,
        "email_captured": job.email_captured
    })


# ---------------------------------------
# List All Jobs
# ---------------------------------------
@api_view(["GET"])
def list_jobs(request):
    """List all segmentation jobs with status and progress"""

    jobs = SegmentationJob.objects.all().order_by("-created_at")

    return Response({
        "total_jobs": jobs.count(),
        "jobs": [
            {
                "id": str(job.job_id),
                "filename": job.filename,
                "timestamp": job.created_at,
                "status": job.status,
                "progress": job.progress,
                "email_captured": job.email_captured
            }
            for job in jobs
        ]
    })