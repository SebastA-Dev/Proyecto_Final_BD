"""ASGI config for svc_infraestructura."""
import os
import sys
from pathlib import Path
from django.core.asgi import get_asgi_application

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
for p in (str(ROOT_DIR), str(ROOT_DIR / 'packages' / 'shared_kernel' / 'src')):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'svc_infraestructura.config.settings')
application = get_asgi_application()
