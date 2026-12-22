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

    @pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-media-plugin-mpv#61", raises=AssertionError)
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

    def test_none_time_pos_does_not_start(self):
        service = self._service()
        service.update_playback_time("time-pos", None)
        self.assertFalse(service._started.is_set())
        service._track_start_callback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
