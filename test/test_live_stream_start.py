"""Live streams report time-pos but never eof-reached False; a position must
count as track start so the start timeout does not fire."""
import unittest
from unittest.mock import MagicMock

import pytest
from ovos_utils.fakebus import FakeBus

from ovos_plugin_mpv import OVOSMPVService


class TestLiveStreamStart(unittest.TestCase):
    def _service(self):
        service = OVOSMPVService({}, bus=FakeBus())
        service._track_start_callback = MagicMock()
        service.ocp_sync_playback = MagicMock()
        return service

    def _calls(self, service):
        """"track" for each start call, None for each end call."""
        return [c.args[0] and "track"
                for c in service._track_start_callback.call_args_list]

    def test_time_pos_marks_start_once(self):
        service = self._service()
        service.update_playback_time("time-pos", 1.2)
        self.assertTrue(service._started.is_set())
        service._track_start_callback.assert_called_once()
        service.update_playback_time("time-pos", 2.4)
        service._track_start_callback.assert_called_once()
        self.assertEqual(service.playback_time, 2.4)

    def test_eof_false_after_time_pos_does_not_restart(self):
        service = self._service()
        service.update_playback_time("time-pos", 1.2)
        service.handle_track_eof_status("eof-reached", False)
        service._track_start_callback.assert_called_once()

    @pytest.mark.xfail(strict=True, reason="ovos-media-plugin-mpv#61")
    def test_late_time_pos_after_the_end_does_not_start(self):
        # mpv sends the last positions of a file after its eof-reached None
        service = self._service()
        service.handle_track_eof_status("eof-reached", False)
        service.update_playback_time("time-pos", 1.2)
        service.handle_track_eof_status("eof-reached", None)
        service.update_playback_time("time-pos", 1.3)
        self.assertEqual(self._calls(service), ["track", None])

    @pytest.mark.xfail(strict=True, reason="ovos-media-plugin-mpv#61")
    def test_time_pos_of_replaced_track_does_not_start_the_next(self):
        service = self._service()
        service.mpv = MagicMock()
        service.load_track("file:///a.wav")
        service.play()
        service.update_playback_time("time-pos", None)
        service.update_playback_time("time-pos", 1.2)
        service.load_track("file:///b.wav")
        service.play()
        # still from a.wav: neither a start nor, with the None, an end of b.wav
        service.update_playback_time("time-pos", 1.3)
        service.handle_track_eof_status("eof-reached", None)
        service.update_playback_time("time-pos", None)
        self.assertEqual(self._calls(service), ["track"])
        service.update_playback_time("time-pos", 0.0)
        self.assertEqual(self._calls(service), ["track", "track"])

    def test_none_time_pos_does_not_start(self):
        service = self._service()
        service.update_playback_time("time-pos", None)
        self.assertFalse(service._started.is_set())
        service._track_start_callback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
