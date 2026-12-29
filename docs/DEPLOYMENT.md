# Deployment Guide

Serve `wsgi:application` behind a TLS reverse proxy with a strong `CONFIGWATCH_SECRET_KEY`.

```bash
gunicorn --bind 0.0.0.0:8000 wsgi:application
```
