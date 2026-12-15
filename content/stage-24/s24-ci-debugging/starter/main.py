from datetime import UTC, datetime, timedelta, timezone

timestamp = datetime(2026, 1, 1, 22, 30, tzinfo=UTC)
report_zone = timezone(timedelta(hours=5))
report_time = timestamp.astimezone(report_zone)
print(timestamp.isoformat())
print(report_time.isoformat())
assert timestamp == report_time
