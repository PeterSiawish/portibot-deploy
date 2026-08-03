import os
import json

JOB_DATA = {}


def load_job_data(app):
    """
    Called once during app startup. Loads every job_data/*.json file into
    the in-memory JOB_DATA dict, keyed by role slug (filename without extension).
    """
    job_data_path = app.config.get("JOB_DATA_DIR")

    for filename in os.listdir(job_data_path):
        if not filename.endswith(".json"):
            continue

        role = filename.replace(".json", "")
        file_path = os.path.join(job_data_path, filename)

        with open(file_path, "r", encoding="utf-8") as f:
            JOB_DATA[role] = json.load(f)
