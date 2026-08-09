"""
Backup and restore service for the SQLite database.
"""

import os
import shutil
from datetime import datetime
from config import Config


def backup_database():
    """Create a timestamped backup of the database file. Returns backup path."""
    db_path = Config.DATABASE
    if not os.path.exists(db_path):
        return None
    backup_dir = Config.BACKUP_FOLDER
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"finance_backup_{timestamp}.db"
    backup_path = os.path.join(backup_dir, backup_name)
    shutil.copy2(db_path, backup_path)
    return backup_path


def list_backups():
    """Return a list of backup files with metadata."""
    backup_dir = Config.BACKUP_FOLDER
    if not os.path.exists(backup_dir):
        return []
    backups = []
    for f in sorted(os.listdir(backup_dir), reverse=True):
        if f.endswith(".db"):
            path = os.path.join(backup_dir, f)
            stat = os.stat(path)
            backups.append({
                "filename": f,
                "path": path,
                "size": stat.st_size,
                "created": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return backups


def restore_database(backup_path):
    """Restore the database from a backup file. Returns True on success."""
    db_path = Config.DATABASE
    if not os.path.exists(backup_path):
        return False
    shutil.copy2(backup_path, db_path)
    return True


def delete_backup(backup_path):
    """Delete a backup file."""
    if os.path.exists(backup_path):
        os.remove(backup_path)
        return True
    return False
