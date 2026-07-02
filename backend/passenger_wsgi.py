"""Plesk / Phusion Passenger giris noktasi.

Plesk'te "Python" uygulamasi olustururken:
    - Application Root:          .../hotel-group-booking/backend
    - Application Startup File:  passenger_wsgi.py
    - Application Entry Point:   application

FastAPI bir ASGI uygulamasidir. Passenger 6+ ASGI'yi otomatik tanir; bu dosya
sadece ASGI uygulamasini `application` adiyla disari acar.

Passenger surumunuz ASGI'yi tanimazsa, README'deki "a2wsgi" veya "uvicorn +
nginx reverse proxy" yontemine bakin.
"""
import os
import sys

# Bu dosyanin bulundugu dizini (backend/) import yoluna ekle.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from app.main import app as application  # noqa: E402
