# 📁 _HENTUBE_/service.py
"""Extração, cache e preparação de streams sem dependência da interface Qt."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit

from .storage import HenTubeStorage


class HenTubeError(RuntimeError):
    """Falha recuperável apresentada ao usuário pelo hen-Tube."""


class HenTubeService:
    PAGE_SIZE = 20
    PAGE_CACHE_TTL = 6 * 60 * 60
    THUMBNAIL_CACHE_TTL = 6 * 60 * 60
    MAX_THUMBNAIL_BYTES = HenTubeStorage.MAX_THUMBNAIL_BYTES
    SHORTS_MAX_SECONDS = 180
    QUALITY_CHOICES = (360, 480, 720, 1080)
    DISCOVERY_QUERY = "vídeos populares Brasil"

    def __init__(self, storage: HenTubeStorage | None = None):
        self.storage = storage

    @staticmethod
    def _import_yt_dlp():
        try:
            import yt_dlp
        except (ImportError, RuntimeError) as error:
            raise HenTubeError(
                "O yt-dlp não está disponível. Instale as dependências do hen-Nave."
            ) from error
        return yt_dlp

    @staticmethod
    def _can_impersonate() -> bool:
        try:
            import curl_cffi  # noqa: F401
        except Exception:
            return False
        return True

    @classmethod
    def _options(cls, *, sponsorblock: bool = False) -> dict[str, Any]:
        options: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": True,
        }
        if cls._can_impersonate():
            options["impersonate"] = "chrome"
        if sponsorblock:
            options["sponsorblock_mark"] = {"sponsor"}
        return options

    @staticmethod
    def _extract(yt_dlp, url: str, options: dict[str, Any]) -> dict[str, Any]:
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(url, download=False)
        if not isinstance(result, dict):
            raise HenTubeError("O yt-dlp não retornou informações para este vídeo.")
        return result

    @classmethod
    def _extract_with_fallback(
        cls,
        yt_dlp,
        url: str,
        options: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        attempts = [dict(options)]
        if options.get("impersonate"):
            without_impersonation = dict(options)
            without_impersonation.pop("impersonate", None)
            attempts.append(without_impersonation)
        if options.get("sponsorblock_mark"):
            without_sponsorblock = dict(attempts[-1])
            without_sponsorblock.pop("sponsorblock_mark", None)
            attempts.append(without_sponsorblock)

        last_error = None
        for attempt in attempts:
            try:
                return cls._extract(yt_dlp, url, attempt), attempt
            except Exception as error:
                last_error = error
        if last_error is not None:
            raise last_error
        raise HenTubeError("Não foi possível consultar o vídeo.")

    @staticmethod
    def _cache_key(query: str, channel_url: str | None = None) -> str:
        if channel_url:
            return f"channel:{channel_url.strip().rstrip('/')}"
        return f"search:{' '.join(str(query or '').split()).casefold()}"

    @staticmethod
    def _safe_webpage_url(entry: dict[str, Any]) -> str:
        candidate = str(
            entry.get("webpage_url")
            or entry.get("original_url")
            or entry.get("url")
            or ""
        ).strip()
        parts = urlsplit(candidate)
        if (
            parts.scheme in {"http", "https"}
            and parts.hostname
            and (
                parts.hostname == "youtube.com"
                or parts.hostname.endswith(".youtube.com")
                or parts.hostname in {"youtu.be", "www.youtube.com", "m.youtube.com"}
            )
        ):
            return candidate
        video_id = str(entry.get("id") or "").strip()
        if not video_id:
            return ""
        return f"https://www.youtube.com/watch?v={video_id}"

    @staticmethod
    def _thumbnail_data(entry: dict[str, Any]) -> tuple[str, int, int]:
        thumbnails = [
            item for item in entry.get("thumbnails") or []
            if isinstance(item, dict) and item.get("url")
        ]
        if thumbnails:
            thumbnail = max(
                thumbnails,
                key=lambda item: (
                    int(item.get("width") or 0) * int(item.get("height") or 0)
                ),
            )
            return (
                str(thumbnail.get("url") or ""),
                int(thumbnail.get("width") or 0),
                int(thumbnail.get("height") or 0),
            )
        return str(entry.get("thumbnail") or ""), 0, 0

    @classmethod
    def normalize_video(cls, entry: dict[str, Any]) -> dict[str, Any] | None:
        video_id = str(entry.get("id") or "").strip()
        webpage_url = cls._safe_webpage_url(entry)
        if not video_id or not webpage_url:
            return None

        thumbnail_url, width, height = cls._thumbnail_data(entry)
        try:
            duration = max(0.0, float(entry.get("duration") or 0))
        except (TypeError, ValueError):
            duration = 0.0

        source_url = " ".join(
            str(entry.get(key) or "")
            for key in ("webpage_url", "original_url", "url")
        ).lower()
        vertical = bool(width and height and height > width)
        duration_signal = bool(duration and duration <= cls.SHORTS_MAX_SECONDS)
        return {
            "video_id": video_id,
            "title": str(entry.get("title") or "Vídeo sem título"),
            "channel": str(
                entry.get("channel")
                or entry.get("uploader")
                or entry.get("channel_id")
                or "Canal não informado"
            ),
            "channel_id": str(entry.get("channel_id") or entry.get("uploader_id") or ""),
            "channel_url": str(
                entry.get("channel_url")
                or entry.get("uploader_url")
                or ""
            ),
            "duration": duration,
            "thumbnail_url": thumbnail_url,
            "thumbnail_width": width,
            "thumbnail_height": height,
            "webpage_url": webpage_url,
            "is_short": (
                "/shorts/" in source_url
                or vertical
                or duration_signal
            ),
        }

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        page_size: int = PAGE_SIZE,
        channel_url: str | None = None,
    ) -> dict[str, Any]:
        clean_query = " ".join(str(query or "").split())
        page = max(1, int(page))
        page_size = max(1, min(50, int(page_size)))
        if not channel_url and not clean_query:
            raise HenTubeError("Digite o que deseja pesquisar.")

        cache_key = self._cache_key(clean_query, channel_url)
        end = page * page_size
        cached = (
            self.storage.get_search_cache(cache_key)
            if self.storage is not None
            else None
        )
        videos = list(cached["videos"]) if cached else []
        complete = bool(cached and cached["complete"])

        if len(videos) < end and not complete:
            try:
                yt_dlp = self._import_yt_dlp()
                if channel_url:
                    target = str(channel_url).rstrip("/")
                    if not target.endswith("/videos"):
                        target += "/videos"
                    extract_target = target
                    options = self._options()
                    options["extract_flat"] = "in_playlist"
                    options["playlistend"] = end
                else:
                    extract_target = f"ytsearch{end}:{clean_query}"
                    options = self._options()
                    options["extract_flat"] = "in_playlist"
                result, _options_used = self._extract_with_fallback(
                    yt_dlp,
                    extract_target,
                    options,
                )
            except Exception as error:
                raise HenTubeError(
                    f"Não foi possível carregar os vídeos: {error}"
                ) from error

            entries = [
                normalized
                for item in result.get("entries") or []
                if isinstance(item, dict)
                if (normalized := self.normalize_video(item)) is not None
            ]
            complete = len(entries) < end or not result.get("entries")
            if self.storage is not None:
                self.storage.save_search_cache(
                    cache_key,
                    entries,
                    complete=complete,
                    ttl=self.PAGE_CACHE_TTL,
                )
            videos = entries

        start = (page - 1) * page_size
        return {
            "videos": videos[start:end],
            "page": page,
            "has_more": (not complete) and len(videos) >= end,
        }

    def recommendations(
        self,
        *,
        page: int = 1,
        page_size: int = PAGE_SIZE,
    ) -> dict[str, Any]:
        """Build a paginated feed from subscriptions and recent history."""
        page = max(1, int(page))
        page_size = max(1, min(20, int(page_size)))
        if self.storage is None:
            return {"videos": [], "page": page, "has_more": False}

        history = self.storage.get_last_watched()
        subscriptions = self.storage.get_subscriptions()
        sources = []
        if subscriptions:
            channel = subscriptions[0]
            if channel.get("channel_url"):
                sources.append(
                    ("", str(channel["channel_url"]), "channel")
                )
        if history and history.get("title"):
            sources.append(
                (str(history["title"])[:160], None, "history")
            )

        source_type = "personalized"
        if not sources:
            # A conta ainda não tem dados suficientes para personalizar o feed.
            # Uma busca ampla evita abrir o hen-Tube com as duas colunas vazias.
            sources.append((self.DISCOVERY_QUERY, None, "discovery"))
            source_type = "discovery"

        portion = max(1, page_size // len(sources))
        last_video_id = str(history.get("video_id") or "") if history else ""
        recommendations = []
        seen = {last_video_id} if last_video_id else set()
        errors = []
        has_more = False
        for query, channel_url, _source in sources:
            try:
                result = self.search(
                    query,
                    page=page,
                    page_size=portion,
                    channel_url=channel_url,
                )
            except HenTubeError as error:
                errors.append(str(error))
                continue
            has_more = has_more or bool(result.get("has_more"))
            for video in result.get("videos") or []:
                video_id = str(video.get("video_id") or "")
                if video_id and video_id not in seen:
                    seen.add(video_id)
                    recommendations.append(video)

        if not recommendations and errors:
            raise HenTubeError(
                "Não foi possível carregar as recomendações: "
                + errors[0]
            )
        return {
            "videos": recommendations[:page_size],
            "page": page,
            "has_more": has_more,
            "source": source_type,
        }

    @staticmethod
    def _progressive_formats(info: dict[str, Any]) -> list[dict[str, Any]]:
        candidates = []
        formats = list(info.get("formats") or [])
        if info.get("url") and info.get("acodec") not in (None, "none") and info.get(
            "vcodec"
        ) not in (None, "none"):
            formats.append(info)
        for item in formats:
            url = str(item.get("url") or "")
            if (
                not url.startswith(("https://", "http://"))
                or item.get("acodec") in (None, "none")
                or item.get("vcodec") in (None, "none")
            ):
                continue
            try:
                height = int(item.get("height") or 0)
            except (TypeError, ValueError):
                height = 0
            if height:
                candidates.append({**item, "height": height})
        return candidates

    @classmethod
    def _select_progressive_format(
        cls,
        info: dict[str, Any],
        requested_height: int,
    ) -> dict[str, Any]:
        candidates = cls._progressive_formats(info)
        if not candidates:
            raise HenTubeError(
                "Este vídeo não oferece um stream único de áudio e vídeo. "
                "Para respeitar a reprodução sem gravar arquivos, ele não pode ser tocado."
            )
        eligible = [
            item for item in candidates
            if item["height"] <= max(1, int(requested_height))
        ]
        if not eligible:
            eligible = candidates
        return max(
            eligible,
            key=lambda item: (
                int(item.get("height") or 0),
                float(item.get("fps") or 0),
                float(item.get("tbr") or 0),
            ),
        )

    @staticmethod
    def _select_separate_formats(
        info: dict[str, Any],
        requested_height: int,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        video_candidates = []
        audio_candidates = []
        for item in info.get("formats") or []:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "")
            if not url.startswith(("https://", "http://")):
                continue
            video_codec = str(item.get("vcodec") or "").lower()
            audio_codec = str(item.get("acodec") or "").lower()
            has_video = bool(video_codec and video_codec != "none")
            has_audio = bool(audio_codec and audio_codec != "none")
            if has_video and not has_audio:
                try:
                    height = int(item.get("height") or 0)
                except (TypeError, ValueError):
                    height = 0
                if height > 0:
                    video_candidates.append({**item, "height": height})
            elif has_audio and not has_video:
                audio_candidates.append(item)

        if not video_candidates or not audio_candidates:
            raise HenTubeError(
                "Este vídeo não oferece faixas de áudio e vídeo compatíveis."
            )

        requested_height = max(1, int(requested_height))
        eligible_video = [
            item
            for item in video_candidates
            if item["height"] <= requested_height
        ]
        if eligible_video:
            selected_video = max(
                eligible_video,
                key=lambda item: (
                    item["height"],
                    float(item.get("fps") or 0),
                    float(item.get("tbr") or 0),
                ),
            )
        else:
            selected_video = min(
                video_candidates,
                key=lambda item: (
                    item["height"],
                    -float(item.get("fps") or 0),
                    -float(item.get("tbr") or 0),
                ),
            )

        def audio_score(item: dict[str, Any]):
            codec = str(item.get("acodec") or "").lower()
            extension = str(item.get("ext") or "").lower()
            try:
                bitrate = float(item.get("abr") or item.get("tbr") or 0)
            except (TypeError, ValueError):
                bitrate = 0.0
            return (
                extension == "m4a",
                "mp4a" in codec or "aac" in codec,
                bitrate,
            )

        selected_audio = max(audio_candidates, key=audio_score)
        return selected_video, selected_audio

    @staticmethod
    def _sponsor_segments(info: dict[str, Any]) -> list[dict[str, Any]]:
        result = []
        for item in info.get("sponsorblock_chapters") or []:
            if not isinstance(item, dict):
                continue
            if item.get("category") != "sponsor" and "sponsor" not in (
                item.get("_categories") or []
            ):
                continue
            try:
                start = max(0.0, float(item["start_time"]))
                end = max(start, float(item["end_time"]))
            except (KeyError, TypeError, ValueError):
                continue
            if end > start:
                result.append({"start": start, "end": end})
        return sorted(result, key=lambda item: item["start"])

    def get_stream(
        self,
        video_url: str,
        *,
        quality: int = 720,
        sponsorblock: bool = False,
    ) -> dict[str, Any]:
        url = str(video_url or "").strip()
        parts = urlsplit(url)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or not (
                parts.hostname == "youtube.com"
                or parts.hostname.endswith(".youtube.com")
                or parts.hostname == "youtu.be"
            )
        ):
            raise HenTubeError("O endereço do vídeo não é válido.")
        try:
            yt_dlp = self._import_yt_dlp()
            options = self._options(sponsorblock=bool(sponsorblock))
            info, _options_used = self._extract_with_fallback(
                yt_dlp,
                url,
                options,
            )
            try:
                selected = self._select_progressive_format(info, quality)
                video_format = None
                audio_format = None
            except HenTubeError:
                selected = None
                video_format, audio_format = self._select_separate_formats(
                    info,
                    quality,
                )
        except HenTubeError:
            raise
        except Exception as error:
            raise HenTubeError(f"Não foi possível preparar o vídeo: {error}") from error

        actual_height = int(
            selected["height"] if selected is not None else video_format["height"]
        )
        segments = self._sponsor_segments(info) if sponsorblock else []
        message = ""
        if actual_height < int(quality):
            message = (
                f"{int(quality)}p não está disponível; "
                f"reproduzindo {actual_height}p sem gravar o vídeo."
            )
        result = {
            "stream_type": "combined" if selected is not None else "split",
            "actual_height": actual_height,
            "title": str(info.get("title") or ""),
            "channel": str(info.get("channel") or info.get("uploader") or ""),
            "duration": max(0.0, float(info.get("duration") or 0)),
            "description": str(info.get("description") or "")[:4000],
            "sponsor_segments": segments,
            "message": message,
        }
        if selected is not None:
            result["stream_url"] = str(selected["url"])
        else:
            result["video_url"] = str(video_format["url"])
            result["audio_url"] = str(audio_format["url"])
        return result

    def get_thumbnail(self, url: str) -> bytes:
        address = str(url or "").strip()
        parts = urlsplit(address)
        if parts.scheme != "https" or not parts.hostname:
            raise HenTubeError("A miniatura não tem um endereço HTTPS válido.")
        if self.storage is not None:
            cached = self.storage.get_thumbnail(address)
            if cached is not None:
                return cached
        request = urllib.request.Request(
            address,
            headers={"User-Agent": "hen-Nave/hen-Tube"},
        )
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                content_type = str(response.headers.get("Content-Type") or "").lower()
                if not content_type.startswith("image/"):
                    raise HenTubeError("O endereço não retornou uma imagem.")
                data = response.read(self.MAX_THUMBNAIL_BYTES + 1)
        except (OSError, urllib.error.URLError, TimeoutError) as error:
            raise HenTubeError("Não foi possível carregar a miniatura.") from error
        if len(data) > self.MAX_THUMBNAIL_BYTES:
            raise HenTubeError("A miniatura excede o limite de tamanho.")
        if not data:
            raise HenTubeError("A miniatura veio vazia.")
        if self.storage is not None:
            self.storage.save_thumbnail(
                address,
                data,
                ttl=self.THUMBNAIL_CACHE_TTL,
            )
        return data
