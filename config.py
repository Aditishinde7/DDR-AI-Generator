"""
config.py
----------
Central configuration for the DDR AI Report Generator.
All folder paths, file size limits, and API settings live here so that
nothing is hard-coded inside app.py or the utils/ modules.
"""

import os
from dotenv import load_dotenv

# Load variables from a .env file (if present) into the environment.
# This is how we keep the Groq API key out of the source code.
load_dotenv()

# ---------------------------------------------------------------------------
# Base directory of the project (the folder this file lives in)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ---------------------------------------------------------------------------
# Folder paths used throughout the app
# ---------------------------------------------------------------------------
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "output")
EXTRACTED_IMAGES_FOLDER = os.path.join(BASE_DIR, "extracted_images")
SESSIONS_FOLDER = os.path.join(BASE_DIR, "sessions")

# Make sure these folders exist when the app starts.
for folder in (UPLOAD_FOLDER, OUTPUT_FOLDER, EXTRACTED_IMAGES_FOLDER, SESSIONS_FOLDER):
    os.makedirs(folder, exist_ok=True)

# ---------------------------------------------------------------------------
# Report history database (SQLite, no server needed)
# ---------------------------------------------------------------------------
HISTORY_DB_PATH = os.path.join(BASE_DIR, "history.db")

# ---------------------------------------------------------------------------
# Upload rules
# ---------------------------------------------------------------------------
ALLOWED_EXTENSIONS = {"pdf"}
MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB max upload size (per file)

# ---------------------------------------------------------------------------
# Groq API settings
# ---------------------------------------------------------------------------
# 1. Create a free account at https://console.groq.com
# 2. Go to https://console.groq.com/keys and click "Create API Key"
# 3. Copy the key and paste it into your .env file as GROQ_API_KEY=...
#
# >>> THIS IS THE ONLY PLACE YOU NEED TO TOUCH TO RUN THE PROJECT <<<
# >>> Put your key in the .env file (see .env.example), NOT here. <<<
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Model name. llama-3.3-70b-versatile is Groq's best general-purpose model
# and is free-tier friendly. You can override this in .env if you want a
# faster/cheaper model (e.g. llama-3.1-8b-instant) or a different one that
# Groq makes available later — see https://console.groq.com/docs/models
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# ---------------------------------------------------------------------------
# Flask settings
# ---------------------------------------------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY", "ddr-ai-report-generator-secret-key")
DEBUG = os.getenv("FLASK_DEBUG", "True") == "True"
