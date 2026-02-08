import os
import sys
from celery import Celery
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'land_registry.settings')

app = Celery('land_registry')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Windows: prefork pool causes PermissionError; use solo pool
if sys.platform == 'win32':
    app.conf.worker_pool = 'solo'

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
