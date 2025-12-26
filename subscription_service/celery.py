import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'subscription_service.settings')

app = Celery('subscription_service')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks()

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

