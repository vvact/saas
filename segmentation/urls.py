from django.urls import path
from .views import (
    health_check,
    segment_customers,
    get_report,
    list_jobs
)

urlpatterns = [
    path("health/", health_check),
    path("segment/", segment_customers),
    path("report/<str:job_id>/", get_report),
    path("jobs/", list_jobs),
]