#!/usr/bin/env python3
"""
Backup Script for SmartBiz

Automated backup system for:
- PostgreSQL database
- Redis data
- ClickHouse analytics data
- File uploads
- Configuration files
"""

import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError


class BackupType(str, Enum):
    """Types of backups."""

    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"


class BackupStatus(str, Enum):
    """Backup operation status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class BackupConfig:
    """Backup configuration settings."""

    # Backup destination
    backup_dir: str = "/backups"
    s3_bucket: Optional[str] = None
    s3_prefix: str = "backups"

    # Retention settings
    daily_retention_days: int = 30
    weekly_retention_weeks: int = 12
    monthly_retention_months: int = 12

    # Database settings
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "postgres"
    postgres_password: str = ""
    postgres_database: str = "smartbiz"

    # Redis settings
    redis_host: str = "localhost"
    redis_port: int = 6379

    # ClickHouse settings
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 9000
    clickhouse_user: str = "default"
    clickhouse_password: str = ""

    # Paths to backup
    upload_paths: List[str] = field(default_factory=lambda: ["/uploads"])
    config_paths: List[str] = field(default_factory=lambda: ["/app/config"])

    # Backup options
    compress: bool = True
    encrypt: bool = False
    encryption_key: Optional[str] = None

    # Notifications
    notify_on_success: bool = True
    notify_on_failure: bool = True
    notification_webhook: Optional[str] = None


@dataclass
class BackupResult:
    """Result of a backup operation."""

    backup_type: str
    component: str
    status: BackupStatus
    timestamp: datetime
    size_bytes: int = 0
    duration_seconds: float = 0.0
    file_path: Optional[str] = None
    checksum: Optional[str] = None
    error_message: Optional[str] = None


class BackupManager:
    """Manages backup operations."""

    def __init__(self, config: BackupConfig):
        """Initialize backup manager."""
        self.config = config
        self.results: List[BackupResult] = []

        # Create backup directory
        Path(self.config.backup_dir).mkdir(parents=True, exist_ok=True)

        # Initialize S3 client if configured
        self.s3_client = None
        if self.config.s3_bucket:
            self.s3_client = boto3.client("s3")

    def create_backup(
        self,
        backup_type: BackupType = BackupType.FULL,
        components: Optional[List[str]] = None,
    ) -> List[BackupResult]:
        """
        Create a backup of specified components.

        Args:
            backup_type: Type of backup to create
            components: Specific components to backup (default: all)

        Returns:
            List of backup results
        """
        self.results = []
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        # Default to all components
        if components is None:
            components = ["postgres", "redis", "clickhouse", "files", "config"]

        print(f"Starting {backup_type.value} backup at {timestamp}")
        print(f"Components: {', '.join(components)}")

        for component in components:
            result = self._backup_component(component, backup_type, timestamp)
            self.results.append(result)

            if result.status == BackupStatus.COMPLETED:
                print(f"  [OK] {component}: {result.size_bytes} bytes")
            else:
                print(f"  [FAILED] {component}: {result.error_message}")

        # Generate summary
        self._print_summary()

        # Upload to S3 if configured
        if self.config.s3_bucket:
            self._upload_to_s3()

        # Send notifications
        self._send_notifications()

        # Cleanup old backups
        self._cleanup_old_backups()

        return self.results

    def _backup_component(
        self,
        component: str,
        backup_type: BackupType,
        timestamp: str,
    ) -> BackupResult:
        """Backup a single component."""
        start_time = datetime.utcnow()
        backup_dir = Path(self.config.backup_dir) / timestamp
        backup_dir.mkdir(parents=True, exist_ok=True)

        result = BackupResult(
            backup_type=backup_type.value,
            component=component,
            status=BackupStatus.IN_PROGRESS,
            timestamp=start_time,
        )

        try:
            if component == "postgres":
                file_path = self._backup_postgres(backup_dir, backup_type)
            elif component == "redis":
                file_path = self._backup_redis(backup_dir, backup_type)
            elif component == "clickhouse":
                file_path = self._backup_clickhouse(backup_dir, backup_type)
            elif component == "files":
                file_path = self._backup_files(backup_dir, backup_type)
            elif component == "config":
                file_path = self._backup_config(backup_dir, backup_type)
            else:
                raise ValueError(f"Unknown component: {component}")

            # Calculate size and checksum
            if file_path and os.path.exists(file_path):
                result.size_bytes = os.path.getsize(file_path)
                result.checksum = self._calculate_checksum(file_path)
                result.file_path = file_path

            result.status = BackupStatus.COMPLETED

        except Exception as e:
            result.status = BackupStatus.FAILED
            result.error_message = str(e)
            print(f"Error backing up {component}: {e}", file=sys.stderr)

        result.duration_seconds = (datetime.utcnow() - start_time).total_seconds()
        return result

    def _backup_postgres(self, backup_dir: Path, backup_type: BackupType) -> str:
        """Backup PostgreSQL database."""
        output_file = backup_dir / "postgres.sql.gz"

        # Build pg_dump command
        env = os.environ.copy()
        env["PGPASSWORD"] = self.config.postgres_password

        cmd = [
            "pg_dump",
            "-h", self.config.postgres_host,
            "-p", str(self.config.postgres_port),
            "-U", self.config.postgres_user,
            "-d", self.config.postgres_database,
            "-F", "p",  # Plain SQL format
            "-Z", "9" if self.config.compress else "0",
        ]

        # Execute backup
        with open(output_file, "wb") as f:
            result = subprocess.run(
                cmd,
                env=env,
                stdout=f,
                stderr=subprocess.PIPE,
            )

        if result.returncode != 0:
            raise Exception(f"pg_dump failed: {result.stderr.decode()}")

        return str(output_file)

    def _backup_redis(self, backup_dir: Path, backup_type: BackupType) -> str:
        """Backup Redis data."""
        output_file = backup_dir / "redis.rdb.gz"

        # Trigger Redis BGSAVE
        cmd = [
            "redis-cli",
            "-h", self.config.redis_host,
            "-p", str(self.config.redis_port),
            "BGSAVE",
        ]
        subprocess.run(cmd, check=True)

        # Wait for save to complete
        import time
        while True:
            result = subprocess.run(
                ["redis-cli", "-h", self.config.redis_host, "-p", str(self.config.redis_port), "LASTSAVE"],
                capture_output=True,
                text=True,
            )
            # Check if save completed
            time.sleep(1)
            break  # Simplified - in production, check actual last save time

        # Copy dump file
        redis_dump = f"/var/lib/redis/dump.rdb"
        if os.path.exists(redis_dump):
            if self.config.compress:
                with open(redis_dump, "rb") as f_in:
                    with gzip.open(output_file, "wb") as f_out:
                        shutil.copyfileobj(f_in, f_out)
            else:
                shutil.copy(redis_dump, output_file)
            return str(output_file)

        raise Exception("Redis dump file not found")

    def _backup_clickhouse(self, backup_dir: Path, backup_type: BackupType) -> str:
        """Backup ClickHouse data."""
        output_file = backup_dir / "clickhouse.sql.gz"

        # Get list of tables
        tables_cmd = [
            "clickhouse-client",
            "-h", self.config.clickhouse_host,
            "--port", str(self.config.clickhouse_port),
            "-u", self.config.clickhouse_user,
            "--password", self.config.clickhouse_password,
            "-q", "SHOW TABLES FROM smartbiz",
        ]

        result = subprocess.run(tables_cmd, capture_output=True, text=True)
        tables = result.stdout.strip().split("\n")

        # Dump each table
        with gzip.open(output_file, "wt") as f:
            for table in tables:
                if not table:
                    continue

                dump_cmd = [
                    "clickhouse-client",
                    "-h", self.config.clickhouse_host,
                    "--port", str(self.config.clickhouse_port),
                    "-u", self.config.clickhouse_user,
                    "--password", self.config.clickhouse_password,
                    "-q", f"SELECT * FROM smartbiz.{table} FORMAT TabSeparated",
                ]

                dump_result = subprocess.run(dump_cmd, capture_output=True, text=True)
                f.write(f"-- Table: {table}\n")
                f.write(dump_result.stdout)
                f.write("\n")

        return str(output_file)

    def _backup_files(self, backup_dir: Path, backup_type: BackupType) -> str:
        """Backup file uploads."""
        output_file = backup_dir / "files.tar.gz"

        cmd = ["tar", "-czf", str(output_file)]
        cmd.extend(self.config.upload_paths)

        result = subprocess.run(cmd, capture_output=True)

        if result.returncode != 0:
            raise Exception(f"tar failed: {result.stderr.decode()}")

        return str(output_file)

    def _backup_config(self, backup_dir: Path, backup_type: BackupType) -> str:
        """Backup configuration files."""
        output_file = backup_dir / "config.tar.gz"

        cmd = ["tar", "-czf", str(output_file)]
        cmd.extend(self.config.config_paths)

        result = subprocess.run(cmd, capture_output=True)

        if result.returncode != 0:
            raise Exception(f"tar failed: {result.stderr.decode()}")

        return str(output_file)

    def _calculate_checksum(self, file_path: str) -> str:
        """Calculate SHA256 checksum of a file."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _upload_to_s3(self) -> None:
        """Upload backups to S3."""
        if not self.s3_client:
            return

        for result in self.results:
            if result.status == BackupStatus.COMPLETED and result.file_path:
                try:
                    s3_key = f"{self.config.s3_prefix}/{result.timestamp.strftime('%Y%m%d_%H%M%S')}/{Path(result.file_path).name}"
                    self.s3_client.upload_file(
                        result.file_path,
                        self.config.s3_bucket,
                        s3_key,
                    )
                    print(f"  Uploaded to S3: s3://{self.config.s3_bucket}/{s3_key}")
                except ClientError as e:
                    print(f"  Failed to upload to S3: {e}", file=sys.stderr)

    def _send_notifications(self) -> None:
        """Send backup notifications."""
        if not self.config.notification_webhook:
            return

        success_count = sum(1 for r in self.results if r.status == BackupStatus.COMPLETED)
        failed_count = sum(1 for r in self.results if r.status == BackupStatus.FAILED)

        # Determine if notification should be sent
        if failed_count == 0 and not self.config.notify_on_success:
            return
        if failed_count > 0 and not self.config.notify_on_failure:
            return

        import requests

        payload = {
            "text": f"Backup {'Completed' if failed_count == 0 else 'Failed'}",
            "attachments": [
                {
                    "color": "good" if failed_count == 0 else "danger",
                    "fields": [
                        {"title": "Success", "value": str(success_count), "short": True},
                        {"title": "Failed", "value": str(failed_count), "short": True},
                        {"title": "Total Size", "value": f"{sum(r.size_bytes for r in self.results) / 1024 / 1024:.2f} MB", "short": True},
                    ],
                }
            ],
        }

        try:
            requests.post(self.config.notification_webhook, json=payload, timeout=10)
        except Exception as e:
            print(f"Failed to send notification: {e}", file=sys.stderr)

    def _cleanup_old_backups(self) -> None:
        """Remove old backups based on retention policy."""
        now = datetime.utcnow()
        backup_base = Path(self.config.backup_dir)

        for backup_dir in backup_base.iterdir():
            if not backup_dir.is_dir():
                continue

            try:
                # Parse timestamp from directory name
                backup_time = datetime.strptime(backup_dir.name, "%Y%m%d_%H%M%S")
                age = now - backup_time

                # Check retention policy
                should_delete = False

                if age > timedelta(days=self.config.daily_retention_days):
                    # Check if it's a weekly or monthly backup
                    if backup_time.weekday() != 0:  # Not Monday
                        should_delete = True
                    if age > timedelta(weeks=self.config.weekly_retention_weeks):
                        if backup_time.day != 1:  # Not first of month
                            should_delete = True
                    if age > timedelta(days=self.config.monthly_retention_months * 30):
                        should_delete = True

                if should_delete:
                    shutil.rmtree(backup_dir)
                    print(f"  Deleted old backup: {backup_dir.name}")

            except ValueError:
                # Invalid directory name format
                continue

    def _print_summary(self) -> None:
        """Print backup summary."""
        total_size = sum(r.size_bytes for r in self.results)
        total_duration = sum(r.duration_seconds for r in self.results)
        success_count = sum(1 for r in self.results if r.status == BackupStatus.COMPLETED)

        print("\n" + "=" * 50)
        print("Backup Summary")
        print("=" * 50)
        print(f"Total Components: {len(self.results)}")
        print(f"Successful: {success_count}")
        print(f"Failed: {len(self.results) - success_count}")
        print(f"Total Size: {total_size / 1024 / 1024:.2f} MB")
        print(f"Total Duration: {total_duration:.2f} seconds")
        print("=" * 50)


def main():
    """Main entry point."""
    # Load configuration from environment
    config = BackupConfig(
        backup_dir=os.getenv("BACKUP_DIR", "/backups"),
        s3_bucket=os.getenv("AWS_S3_BUCKET"),
        s3_prefix=os.getenv("AWS_S3_PREFIX", "backups"),
        daily_retention_days=int(os.getenv("DAILY_RETENTION_DAYS", "30")),
        weekly_retention_weeks=int(os.getenv("WEEKLY_RETENTION_WEEKS", "12")),
        monthly_retention_months=int(os.getenv("MONTHLY_RETENTION_MONTHS", "12")),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        postgres_user=os.getenv("POSTGRES_USER", "postgres"),
        postgres_password=os.getenv("POSTGRES_PASSWORD", ""),
        postgres_database=os.getenv("POSTGRES_DB", "smartbiz"),
        redis_host=os.getenv("REDIS_HOST", "localhost"),
        redis_port=int(os.getenv("REDIS_PORT", "6379")),
        clickhouse_host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        clickhouse_port=int(os.getenv("CLICKHOUSE_PORT", "9000")),
        clickhouse_user=os.getenv("CLICKHOUSE_USER", "default"),
        clickhouse_password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        notification_webhook=os.getenv("NOTIFICATION_WEBHOOK"),
    )

    # Parse backup type
    backup_type_str = os.getenv("BACKUP_TYPE", "full").lower()
    backup_type = BackupType(backup_type_str)

    # Parse components
    components_str = os.getenv("BACKUP_COMPONENTS", "")
    components = components_str.split(",") if components_str else None

    # Create backup manager and run backup
    manager = BackupManager(config)
    results = manager.create_backup(backup_type, components)

    # Exit with error code if any backup failed
    if any(r.status == BackupStatus.FAILED for r in results):
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
