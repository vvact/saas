# segmentation/models.py
from django.db import models
from django.conf import settings
import uuid

class SegmentationJob(models.Model):
    STATUS_CHOICES = [
        ("queued", "Queued"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    # Optional user if job is anonymous
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="segmentation_jobs",
        null=True,
        blank=True
    )

    # Use UUID for unique job ID
    job_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    filename = models.CharField(max_length=255)

    results = models.JSONField(null=True, blank=True)  # store ML results
    preview = models.JSONField(null=True, blank=True)  # <<-- add this for live preview

    email = models.EmailField(null=True, blank=True)
    email_captured = models.BooleanField(default=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="queued")
    progress = models.IntegerField(default=0)  # 0-100 for progress bar

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    captured_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.filename} ({self.job_id}) - {self.status}"