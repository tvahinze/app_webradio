"""Audio-Wiedergabe für Webradio-Streams über libVLC."""

from __future__ import annotations

import threading


class PlayerError(RuntimeError):
    pass


class RadioPlayer:
    def __init__(self, vlc_module=None):
        self._vlc = vlc_module
        self._instance = None
        self._media_player = None
        self._lock = threading.Lock()
        self.current_url = ""
        self._volume = 80

    def _ensure_backend(self):
        if self._media_player is not None:
            return
        if self._vlc is None:
            try:
                import vlc as vlc_module
            except Exception as exc:
                raise PlayerError(
                    "python-vlc / VLC nicht gefunden. Bitte VLC Media Player installieren."
                ) from exc
            self._vlc = vlc_module
        self._instance = self._vlc.Instance("--no-video", "--quiet")
        self._media_player = self._instance.media_player_new()
        self._media_player.audio_set_volume(self._volume)

    def play(self, url):
        stream = str(url or "").strip()
        if not stream:
            raise PlayerError("Keine Stream-URL angegeben.")
        with self._lock:
            self._ensure_backend()
            media = self._instance.media_new(stream)
            self._media_player.set_media(media)
            result = self._media_player.play()
            if result == -1:
                raise PlayerError(f"Wiedergabe fehlgeschlagen: {stream}")
            self.current_url = stream
            self._media_player.audio_set_volume(self._volume)
        return stream

    def stop(self):
        with self._lock:
            if self._media_player is not None:
                self._media_player.stop()
            self.current_url = ""

    def is_playing(self):
        with self._lock:
            if self._media_player is None:
                return False
            try:
                return bool(self._media_player.is_playing())
            except Exception:
                return False

    def set_volume(self, value):
        try:
            volume = int(value)
        except (TypeError, ValueError):
            volume = 80
        volume = max(0, min(volume, 100))
        self._volume = volume
        with self._lock:
            if self._media_player is not None:
                self._media_player.audio_set_volume(volume)
        return volume

    def now_playing(self):
        with self._lock:
            if self._media_player is None:
                return ""
            try:
                media = self._media_player.get_media()
                if media is None:
                    return ""
                media.parse_with_options(0, 0)
                meta = media.get_meta(self._vlc.Meta.NowPlaying) if self._vlc else None
                if not meta:
                    meta = media.get_meta(self._vlc.Meta.Title) if self._vlc else None
                return str(meta or "")
            except Exception:
                return ""
