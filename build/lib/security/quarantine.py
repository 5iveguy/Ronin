import os
import shutil
from config.loader import load_config


def quarantine_file(event):
    config = load_config()
    quarantine_dir = config["quarantine_directory"]

    # Ensure quarantine directory exists
    os.makedirs(quarantine_dir, exist_ok=True)

    # Build destination path
    filename = os.path.basename(event.file_path)
    destination = os.path.join(quarantine_dir, filename)

    # Move file
    shutil.move(event.file_path, destination)

    return destination
