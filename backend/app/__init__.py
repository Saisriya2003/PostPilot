# Backend application package
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables first (explicit path so cwd / user env cannot win)
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)
