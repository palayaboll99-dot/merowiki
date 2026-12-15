import os
import sys
import logging

DJANGO_PROJECT_DIR = "/home4/merowik1/merowiki_project/backend/mero_wiki"
LOG_FILE = "/home4/merowik1/merowiki/django_errors.log"

# Configure application logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.ERROR,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# Capture uncaught Python errors
logging.captureWarnings(True)

if DJANGO_PROJECT_DIR not in sys.path:
    sys.path.insert(0, DJANGO_PROJECT_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mero_wiki.settings")

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
