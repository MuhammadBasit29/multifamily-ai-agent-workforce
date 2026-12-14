"""Load settings from backend/.env once, for the whole app.

Any module that reads environment variables imports this first.
"""

from dotenv import load_dotenv

load_dotenv()
