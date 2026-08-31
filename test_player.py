import unittest

from player import PlayerError, RadioPlayer


class FakeMediaPlayer:
    def __init__(self):
        self.volume = 0
        self.playing = False
        self.media = None

    def audio_set_volume(self, value):
        self.volume = value

    def set_media(self, media):
        self.media = media

    def play(self):
        self.playing = True
        return 0

    def stop(self):
        self.playing = False

    def is_playing(self):
        return self.playing

    def get_media(self):
        return None


class FakeInstance:
    def __init__(self):
        self.player = FakeMediaPlayer()

    def media_player_new(self):
        return self.player

    def media_new(self, url):
        return url


class FakeVlc:
    def Instance(self, *_args):
        self.instance = FakeInstance()
        return self.instance


class PlayerTests(unittest.TestCase):
    def test_play_and_stop(self):
        player = RadioPlayer(vlc_module=FakeVlc())
        url = player.play("http://example/stream")
        self.assertEqual(url, "http://example/stream")
        self.assertTrue(player.is_playing())
        player.stop()
        self.assertFalse(player.is_playing())
        self.assertEqual(player.current_url, "")

    def test_play_requires_url(self):
        player = RadioPlayer(vlc_module=FakeVlc())
        with self.assertRaises(PlayerError):
            player.play("  ")

    def test_volume_clamped(self):
        player = RadioPlayer(vlc_module=FakeVlc())
        player.play("http://example/stream")
        self.assertEqual(player.set_volume(250), 100)
        self.assertEqual(player.set_volume(-5), 0)


if __name__ == "__main__":
    unittest.main()
