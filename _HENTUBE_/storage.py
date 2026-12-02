# 📁 _HENTUBE_/storage.py
"""Persistência e cache locais do hen-Tube, separados do histórico web."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


class HenTubeStorage:
    """Armazena somente dados do hen-Tube; nunca recebe URLs de stream."""

    DEFAULT_CACHE_TTL = 6 * 60 * 60
    MAX_THUMBNAIL_BYTES = 2 * 1024 * 1024
    _VIDEO_FIELDS = {
        "video_id",
        "title",
        "channel",
        "channel_id",
        "channel_url",
        "duration",
        "thumbnail_url",
        "thumbnail_width",
        "thumbnail_height",
        "webpage_url",
        "is_short",
    }

    def __init__(self, database_path: str | Path, *, persistent: bool = True):
        self.persistent = bool(persistent)
        if self.persistent:
            self.database_path = Path(database_path)
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            connect_path = str(self.database_path)
        else:
            self.database_path = None
            connect_path = ":memory:"

        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            connect_path,
            timeout=10,
            check_same_thread=False,
        )
        self._connection.row_factory = sqlite3.Row
        with self._lock, self._connection:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    videos_json TEXT NOT NULL,
                    complete INTEGER NOT NULL DEFAULT 0,
                    expires_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS thumbnail_cache (
                    url TEXT PRIMARY KEY,
                    image BLOB NOT NULL,
                    expires_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS watch_history (
                    video_id TEXT PRIMARY KEY,
                    webpage_url TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    channel TEXT NOT NULL DEFAULT '',
                    channel_id TEXT NOT NULL DEFAULT '',
                    duration REAL NOT NULL DEFAULT 0,
                    thumbnail_url TEXT NOT NULL DEFAULT '',
                    position REAL NOT NULL DEFAULT 0,
                    watched_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS favorites (
                    video_id TEXT PRIMARY KEY,
                    webpage_url TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    channel TEXT NOT NULL DEFAULT '',
                    channel_id TEXT NOT NULL DEFAULT '',
                    channel_url TEXT NOT NULL DEFAULT '',
                    added_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS subscriptions (
                    channel_id TEXT PRIMARY KEY,
                    channel TEXT NOT NULL DEFAULT '',
                    channel_url TEXT NOT NULL,
                    added_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )
            history_columns = {
                row["name"]
                for row in self._connection.execute(
                    "PRAGMA table_info(watch_history)"
                ).fetchall()
            }
            if "thumbnail_url" not in history_columns:
                self._connection.execute(
                    "ALTER TABLE watch_history ADD COLUMN "
                    "thumbnail_url TEXT NOT NULL DEFAULT ''"
                )

    @classmethod
    def _clean_video(cls, video: dict[str, Any]) -> dict[str, Any]:
        """Whitelist card fields so signed media URLs cannot enter the cache."""
        return {
            key: video[key]
            for key in cls._VIDEO_FIELDS
            if key in video and video[key] is not None
        }

    def get_search_cache(self, cache_key: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT videos_json, complete, expires_at FROM search_cache "
                "WHERE cache_key = ?",
                (str(cache_key),),
            ).fetchone()
            if row is None:
                return None
            if float(row["expires_at"]) <= time.time():
                with self._connection:
                    self._connection.execute(
                        "DELETE FROM search_cache WHERE cache_key = ?",
                        (str(cache_key),),
                    )
                return None
            try:
                videos = json.loads(row["videos_json"])
            except (TypeError, json.JSONDecodeError):
                return None
        if not isinstance(videos, list):
            return None
        return {
            "videos": [
                self._clean_video(video)
                for video in videos
                if isinstance(video, dict)
            ],
            "complete": bool(row["complete"]),
        }

    def save_search_cache(
        self,
        cache_key: str,
        videos: list[dict[str, Any]],
        *,
        complete: bool = False,
        ttl: int = DEFAULT_CACHE_TTL,
    ) -> None:
        clean = [self._clean_video(video) for video in videos]
        encoded = json.dumps(clean, ensure_ascii=False, separators=(",", ":"))
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO search_cache(cache_key, videos_json, complete, expires_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    videos_json = excluded.videos_json,
                    complete = excluded.complete,
                    expires_at = excluded.expires_at
                """,
                (
                    str(cache_key),
                    encoded,
                    int(bool(complete)),
                    time.time() + max(1, int(ttl)),
                ),
            )

    def get_thumbnail(self, url: str) -> bytes | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT image, expires_at FROM thumbnail_cache WHERE url = ?",
                (str(url),),
            ).fetchone()
            if row is None:
                return None
            if float(row["expires_at"]) <= time.time():
                with self._connection:
                    self._connection.execute(
                        "DELETE FROM thumbnail_cache WHERE url = ?",
                        (str(url),),
                    )
                return None
            return bytes(row["image"])

    def save_thumbnail(
        self,
        url: str,
        image: bytes,
        *,
        ttl: int = DEFAULT_CACHE_TTL,
    ) -> bool:
        data = bytes(image)
        if not url or not data or len(data) > self.MAX_THUMBNAIL_BYTES:
            return False
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO thumbnail_cache(url, image, expires_at)
                VALUES (?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    image = excluded.image,
                    expires_at = excluded.expires_at
                """,
                (str(url), sqlite3.Binary(data), time.time() + max(1, int(ttl))),
            )
        return True

    def save_progress(self, video: dict[str, Any], position: float) -> bool:
        video = self._clean_video(video)
        video_id = str(video.get("video_id") or "").strip()
        webpage_url = str(video.get("webpage_url") or "").strip()
        if not video_id or not webpage_url:
            return False
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO watch_history(
                    video_id, webpage_url, title, channel, channel_id,
                    duration, thumbnail_url, position, watched_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(video_id) DO UPDATE SET
                    webpage_url = excluded.webpage_url,
                    title = excluded.title,
                    channel = excluded.channel,
                    channel_id = excluded.channel_id,
                    duration = excluded.duration,
                    thumbnail_url = excluded.thumbnail_url,
                    position = excluded.position,
                    watched_at = excluded.watched_at
                """,
                (
                    video_id,
                    webpage_url,
                    str(video.get("title") or ""),
                    str(video.get("channel") or ""),
                    str(video.get("channel_id") or ""),
                    max(0.0, float(video.get("duration") or 0)),
                    str(video.get("thumbnail_url") or ""),
                    max(0.0, float(position)),
                    time.time(),
                ),
            )
        return True

    def get_history(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT video_id, webpage_url, title, channel, channel_id,
                       duration, thumbnail_url, position, watched_at
                FROM watch_history ORDER BY watched_at DESC LIMIT ?
                """,
                (max(1, int(limit)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_last_watched(self) -> dict[str, Any] | None:
        history = self.get_history(limit=1)
        return history[0] if history else None

    def clear_history(self) -> None:
        with self._lock, self._connection:
            self._connection.execute("DELETE FROM watch_history")

    def is_favorite(self, video_id: str) -> bool:
        with self._lock:
            return self._connection.execute(
                "SELECT 1 FROM favorites WHERE video_id = ?",
                (str(video_id),),
            ).fetchone() is not None

    def toggle_favorite(self, video: dict[str, Any]) -> bool:
        video = self._clean_video(video)
        video_id = str(video.get("video_id") or "").strip()
        webpage_url = str(video.get("webpage_url") or "").strip()
        if not video_id or not webpage_url:
            return False
        with self._lock, self._connection:
            exists = self._connection.execute(
                "SELECT 1 FROM favorites WHERE video_id = ?",
                (video_id,),
            ).fetchone()
            if exists:
                self._connection.execute(
                    "DELETE FROM favorites WHERE video_id = ?",
                    (video_id,),
                )
                return False
            self._connection.execute(
                """
                INSERT INTO favorites(
                    video_id, webpage_url, title, channel, channel_id,
                    channel_url, added_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    video_id,
                    webpage_url,
                    str(video.get("title") or ""),
                    str(video.get("channel") or ""),
                    str(video.get("channel_id") or ""),
                    str(video.get("channel_url") or ""),
                    time.time(),
                ),
            )
        return True

    def get_favorites(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT video_id, webpage_url, title, channel, channel_id,
                       channel_url, added_at
                FROM favorites ORDER BY added_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def toggle_subscription(
        self,
        channel_id: str,
        channel: str,
        channel_url: str,
    ) -> bool:
        channel_id = str(channel_id or "").strip()
        channel_url = str(channel_url or "").strip()
        if not channel_id or not channel_url:
            return False
        with self._lock, self._connection:
            exists = self._connection.execute(
                "SELECT 1 FROM subscriptions WHERE channel_id = ?",
                (channel_id,),
            ).fetchone()
            if exists:
                self._connection.execute(
                    "DELETE FROM subscriptions WHERE channel_id = ?",
                    (channel_id,),
                )
                return False
            self._connection.execute(
                "INSERT INTO subscriptions(channel_id, channel, channel_url, added_at) "
                "VALUES (?, ?, ?, ?)",
                (channel_id, str(channel or ""), channel_url, time.time()),
            )
        return True

    def get_subscriptions(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT channel_id, channel, channel_url, added_at
                FROM subscriptions ORDER BY channel COLLATE NOCASE
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._connection.execute(
                "SELECT value FROM settings WHERE key = ?",
                (str(key),),
            ).fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["value"])
        except (TypeError, json.JSONDecodeError):
            return default

    def set_setting(self, key: str, value: Any) -> None:
        encoded = json.dumps(value, ensure_ascii=False)
        with self._lock, self._connection:
            self._connection.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (str(key), encoded),
            )

    def close(self) -> None:
        with self._lock:
            self._connection.close()
