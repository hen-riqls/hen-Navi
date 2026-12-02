# 📁 tests/test_hentube.py
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _HENTUBE_.service import HenTubeError, HenTubeService
from _HENTUBE_.storage import HenTubeStorage


class HenTubeStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.database = Path(self.temp_dir.name) / "hen-tube.sqlite"
        self.video = {
            "video_id": "video-1",
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
            "title": "Example",
            "channel": "Channel",
            "channel_id": "channel-1",
            "channel_url": "https://www.youtube.com/@channel",
            "duration": 120,
            "thumbnail_url": "https://i.ytimg.com/vi/video-1/hqdefault.jpg",
            "stream_url": "https://cdn.example.invalid/temporary",
        }

    def test_persistent_history_and_search_cache_exclude_stream_urls(self):
        storage = HenTubeStorage(self.database)
        storage.save_search_cache("search:example", [self.video])
        storage.save_progress(self.video, 38)
        storage.close()

        reopened = HenTubeStorage(self.database)
        cached = reopened.get_search_cache("search:example")
        history = reopened.get_history()
        self.assertNotIn("stream_url", cached["videos"][0])
        self.assertNotIn("stream_url", history[0])
        self.assertEqual(history[0]["position"], 38)
        self.assertEqual(history[0]["thumbnail_url"], self.video["thumbnail_url"])
        reopened.close()

    def test_private_storage_is_memory_only(self):
        private = HenTubeStorage(self.database, persistent=False)
        private.save_progress(self.video, 12)
        self.assertEqual(len(private.get_history()), 1)
        private.close()
        self.assertFalse(self.database.exists())

    def test_recommendations_combine_subscriptions_and_recent_history(self):
        storage = HenTubeStorage(self.database)
        storage.save_progress(self.video, 10)
        storage.toggle_subscription(
            "channel-2",
            "Subscribed",
            "https://www.youtube.com/@subscribed",
        )
        service = HenTubeService(storage)
        with patch.object(
            service,
            "search",
            side_effect=[
                {
                    "videos": [{"video_id": "subscription-video"}],
                    "has_more": False,
                },
                {
                    "videos": [
                        {"video_id": "history-video"},
                        {"video_id": "video-1"},
                    ],
                    "has_more": False,
                },
            ],
        ):
            result = service.recommendations(page_size=20)
        self.assertEqual(
            [item["video_id"] for item in result["videos"]],
            ["subscription-video", "history-video"],
        )
        storage.close()

    def test_recommendations_use_discovery_search_for_new_profile(self):
        storage = HenTubeStorage(self.database)
        service = HenTubeService(storage)
        suggested_video = {"video_id": "discovery-video"}

        with patch.object(
            service,
            "search",
            return_value={"videos": [suggested_video], "has_more": False},
        ) as search:
            result = service.recommendations(page_size=20)

        search.assert_called_once_with(
            HenTubeService.DISCOVERY_QUERY,
            page=1,
            page_size=20,
            channel_url=None,
        )
        self.assertEqual(result["videos"], [suggested_video])
        self.assertEqual(result["source"], "discovery")
        storage.close()

    def test_discovery_recommendations_support_next_page(self):
        storage = HenTubeStorage(self.database)
        service = HenTubeService(storage)
        next_video = {"video_id": "discovery-video-21"}
        with patch.object(
            service,
            "search",
            return_value={
                "videos": [next_video],
                "page": 2,
                "has_more": True,
            },
        ) as search:
            result = service.recommendations(page=2, page_size=20)

        search.assert_called_once_with(
            HenTubeService.DISCOVERY_QUERY,
            page=2,
            page_size=20,
            channel_url=None,
        )
        self.assertEqual(result["videos"], [next_video])
        self.assertEqual(result["page"], 2)
        self.assertTrue(result["has_more"])
        storage.close()


class HenTubeServiceTests(unittest.TestCase):
    def test_normalization_uses_short_url_and_vertical_thumbnail_signals(self):
        short = HenTubeService.normalize_video(
            {
                "id": "short-1",
                "url": "https://www.youtube.com/shorts/short-1",
                "thumbnails": [{"url": "https://img.example/1", "width": 90, "height": 160}],
            }
        )
        normal = HenTubeService.normalize_video(
            {
                "id": "video-1",
                "url": "https://www.youtube.com/watch?v=video-1",
                "duration": 240,
                "thumbnails": [{"url": "https://img.example/2", "width": 320, "height": 180}],
            }
        )
        self.assertTrue(short["is_short"])
        self.assertFalse(normal["is_short"])
        self.assertEqual(short["thumbnail_width"], 90)
        self.assertEqual(short["thumbnail_height"], 160)

    def test_progressive_selection_and_sponsor_segments(self):
        info = {
            "formats": [
                {
                    "url": "https://cdn.example.invalid/360",
                    "height": 360,
                    "acodec": "mp4a.40.2",
                    "vcodec": "avc1",
                },
                {
                    "url": "https://cdn.example.invalid/720",
                    "height": 720,
                    "acodec": "mp4a.40.2",
                    "vcodec": "avc1",
                },
                {
                    "url": "https://cdn.example.invalid/video-only",
                    "height": 1080,
                    "acodec": "none",
                    "vcodec": "avc1",
                },
            ],
            "sponsorblock_chapters": [
                {
                    "category": "sponsor",
                    "start_time": 20,
                    "end_time": 34.5,
                },
                {
                    "category": "intro",
                    "start_time": 0,
                    "end_time": 10,
                },
            ],
        }
        selected = HenTubeService._select_progressive_format(info, 1080)
        segments = HenTubeService._sponsor_segments(info)
        self.assertEqual(selected["height"], 720)
        self.assertEqual(segments, [{"start": 20.0, "end": 34.5}])

    def test_separate_audio_and_video_formats_are_selected(self):
        info = {
            "formats": [
                {
                    "url": "https://cdn.example.invalid/video-360",
                    "height": 360,
                    "vcodec": "avc1",
                    "acodec": "none",
                    "tbr": 500,
                },
                {
                    "url": "https://cdn.example.invalid/video-720",
                    "height": 720,
                    "vcodec": "avc1",
                    "acodec": "none",
                    "tbr": 1500,
                },
                {
                    "url": "https://cdn.example.invalid/audio",
                    "vcodec": "none",
                    "acodec": "mp4a.40.2",
                    "ext": "m4a",
                    "abr": 128,
                },
            ]
        }

        video, audio = HenTubeService._select_separate_formats(info, 480)

        self.assertEqual(video["height"], 360)
        self.assertEqual(video["url"], "https://cdn.example.invalid/video-360")
        self.assertEqual(audio["url"], "https://cdn.example.invalid/audio")

    def test_get_stream_falls_back_to_separate_audio_and_video(self):
        info = {
            "id": "video-1",
            "title": "Split streams",
            "duration": 95,
            "formats": [
                {
                    "url": "https://cdn.example.invalid/video",
                    "height": 720,
                    "vcodec": "avc1",
                    "acodec": "none",
                    "tbr": 1500,
                },
                {
                    "url": "https://cdn.example.invalid/audio",
                    "vcodec": "none",
                    "acodec": "mp4a.40.2",
                    "ext": "m4a",
                    "abr": 128,
                },
            ],
        }
        service = HenTubeService()
        with (
            patch.object(service, "_import_yt_dlp", return_value=object()),
            patch.object(
                service,
                "_extract_with_fallback",
                return_value=(info, {}),
            ),
        ):
            result = service.get_stream(
                "https://www.youtube.com/watch?v=video-1",
                quality=720,
            )

        self.assertEqual(result["stream_type"], "split")
        self.assertEqual(
            result["video_url"],
            "https://cdn.example.invalid/video",
        )
        self.assertEqual(
            result["audio_url"],
            "https://cdn.example.invalid/audio",
        )
        self.assertEqual(result["duration"], 95)

    def test_separate_format_selection_fails_clearly_without_both_tracks(self):
        with self.assertRaisesRegex(HenTubeError, "faixas de áudio e vídeo"):
            HenTubeService._select_separate_formats(
                {
                    "formats": [
                        {
                            "url": "https://cdn.example.invalid/video",
                            "height": 720,
                            "vcodec": "avc1",
                            "acodec": "none",
                        }
                    ]
                },
                720,
            )

    def test_sponsorblock_failure_falls_back_to_unmarked_extraction(self):
        attempts = []

        class FakeYoutubeDL:
            def __init__(self, options):
                attempts.append(dict(options))
                if options.get("sponsorblock_mark"):
                    raise RuntimeError("SponsorBlock unavailable")

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def extract_info(self, _url, download=False):
                return {"id": "video-1"}

        class FakeYtDlp:
            YoutubeDL = FakeYoutubeDL

        info, options = HenTubeService._extract_with_fallback(
            FakeYtDlp,
            "https://www.youtube.com/watch?v=video-1",
            {
                "impersonate": "chrome",
                "sponsorblock_mark": {"sponsor"},
            },
        )
        self.assertEqual(info["id"], "video-1")
        self.assertNotIn("sponsorblock_mark", options)
        self.assertEqual(len(attempts), 3)


if __name__ == "__main__":
    unittest.main()
