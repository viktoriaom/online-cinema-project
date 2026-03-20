from celery import Celery

celery_app = Celery(
    "online_cinema",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/1",
    include=["tasks"]
)

celery_app.conf.timezone = "UTC"
celery_app.conf.enable_utc = True
