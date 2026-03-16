from celery import shared_task
from datetime import datetime
import io
import csv
import openpyxl

from .models import SegmentationJob
from .segmentation_engine import CustomerSegmentationEngine

engine = CustomerSegmentationEngine()


@shared_task(bind=True)
def run_segmentation_job(self, job_id, file_bytes=None, file_name=None):
    """
    Efficient customer segmentation for CSV/Excel.
    Works for any file size, updates progress + preview in the DB.
    """
    try:
        job = SegmentationJob.objects.get(job_id=job_id)
        job.status = "processing"
        job.progress = 0
        job.results = []
        job.preview = []
        job.save()

        # Load file as stream
        if file_bytes:
            filename = file_name
            content = io.BytesIO(file_bytes)
        elif hasattr(job, "file"):
            filename = getattr(job, "filename", "uploaded_file.csv")
            content = io.BytesIO(job.file.read())
        else:
            raise ValueError("File not found for the job")

        results = []
        preview_rows = []
        preview_limit = 10  # first rows to show immediately

        if filename.endswith(".csv"):
            text_stream = io.TextIOWrapper(content, encoding="utf-8")
            reader = csv.DictReader(text_stream)
            # Count total rows safely without consuming reader
            total_rows = sum(1 for _ in csv.reader(io.TextIOWrapper(io.BytesIO(file_bytes or b''), encoding='utf-8'))) - 1
            if total_rows <= 0:
                total_rows = 1  # prevent division by zero
            text_stream.seek(0)
            reader = csv.DictReader(text_stream)

            for idx, row in enumerate(reader, start=1):
                processed = engine.process_row(row)
                results.append(processed)
                if idx <= preview_limit:
                    preview_rows.append(processed)

                # Save progress every 50 rows or at the end
                if idx % 50 == 0 or idx == total_rows:
                    job.results = results
                    job.preview = preview_rows
                    job.progress = min(10 + int((idx / total_rows) * 90), 99)
                    job.save()

        elif filename.endswith((".xlsx", ".xls")):
            wb = openpyxl.load_workbook(content, read_only=True)
            ws = wb.active
            rows_iter = ws.iter_rows(values_only=True)
            headers = next(rows_iter)
            total_rows = ws.max_row - 1
            if total_rows <= 0:
                total_rows = 1

            for idx, row in enumerate(rows_iter, start=1):
                row_dict = dict(zip(headers, row))
                processed = engine.process_row(row_dict)
                results.append(processed)
                if idx <= preview_limit:
                    preview_rows.append(processed)

                if idx % 50 == 0 or idx == total_rows:
                    job.results = results
                    job.preview = preview_rows
                    job.progress = min(10 + int((idx / total_rows) * 90), 99)
                    job.save()
        else:
            raise ValueError("Unsupported file format")

        # Final save
        job.results = results
        job.preview = preview_rows
        job.status = "completed"
        job.progress = 100
        job.completed_at = datetime.now()
        job.save()

    except Exception as e:
        job.status = "failed"
        job.progress = 0
        job.save()
        raise self.retry(exc=e, countdown=5, max_retries=3)