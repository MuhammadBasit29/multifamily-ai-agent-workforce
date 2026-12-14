import os

# Tests use their own database file so they never touch your dev data.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
