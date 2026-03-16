from django.contrib import admin
from .models import SegmentationJob


@admin.register(SegmentationJob)
class SegmentationJobAdmin(admin.ModelAdmin):

    list_display = (
        "job_id",
        "filename",
        "user",
        "email_captured",
        "created_at",
    )

    search_fields = ("filename", "email")