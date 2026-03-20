from celery.schedules import crontab
from celery_config import celery_app

celery_app.conf.beat_schedule = {
    "delete-expired-activation-tokens-every-hour": {
        "task": "tasks.delete_expired_activation_tokens",
        "schedule": crontab(minute="0"),  # every hour at :00
    },
}
