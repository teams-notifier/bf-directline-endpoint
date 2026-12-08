#!/usr/bin/env python3
import os

# app.py builds the Bot Framework adapter at import time and refuses to do so without credentials.
os.environ.setdefault("MICROSOFT_APP_ID", "test-app-id")
os.environ.setdefault("MICROSOFT_APP_PASSWORD", "test-app-password")
