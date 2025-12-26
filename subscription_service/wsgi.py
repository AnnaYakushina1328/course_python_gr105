# WSGI config для subscription_service 

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'subscription_service.settings')

application = get_wsgi_application()

