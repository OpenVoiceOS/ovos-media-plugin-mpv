"""MediaBackend v2 conformance: ovoscope's harness against the mpv backends."""
import itertools
from unittest.mock import MagicMock, patch

import pytest
from ovoscope.media_backend import MediaBackendConformanceHarness

import ovos_plugin_mpv
from ovos_plugin_mpv import MPVOCPAudioService, MPVOCPVideoService


class FakeMPV(MagicMock):
    """The MagicMock that the other tests patch in for ``MPV``, extended to
    call the bound observers in the order that mpv sends its events."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__dict__.update(
            _observers={}, _events={}, _ids=itertools.count(1),
            _entry=None, _started=False, _fail_next=False, _pause=False)
        self.bind_property_observer.side_effect = self._observers.__setitem__
        self.bind_event.side_effect = self._events.__setitem__
        self.command.side_effect = self._command

    def _get_child_mock(self, **kwargs):
        return MagicMock(**kwargs)

    def __setattr__(self, name, value):
        if name != "pause":
            return super().__setattr__(name, value)
        changed = value != self._pause
        self.__dict__["_pause"] = value
        if changed:
            self._observers["pause"]("pause", value)
        if not value and self._entry and not self._started:
            self.__dict__["_started"] = True
            self._observers["eof-reached"]("eof-reached", False)

    def end_file(self, reason, entry=None, **data):
        self.__dict__["_started"] = False
        self._events["end-file"]({"event": "end-file", "reason": reason,
                                  "playlist_entry_id": entry or self._entry,
                                  **data})

    def _command(self, name, *args):
        if name == "loadfile":
            if self._entry:  # loadfile replaces the playing entry
                self.end_file("stop")
            entry = next(self._ids)
            self.__dict__["_entry"] = entry
            if self._fail_next:
                # mpv can send end-file of the new entry before the reply
                self.__dict__.update(_fail_next=False, _entry=None)
                self.end_file("error", entry, file_error="unrecognized file format")
            return {"playlist_entry_id": entry}
        if name == "stop" and self._entry:
            entry, self.__dict__["_entry"] = self._entry, None
            self.end_file("stop", entry)


class MPVConformanceDriver:
    SUPPORTS_FAILED_START = True
    CHECK_FAILED_START_ORDER = True
    CHECK_RESUME_NO_TRACK_START = True
    backend_class = None

    def make_backend(self):
        self.fake = None

        def make_fake():
            self.fake = FakeMPV()
            return self.fake

        patcher = patch.object(ovos_plugin_mpv, "MPV", side_effect=make_fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.backend_class({})

    def finish_track(self):
        self.fake.end_file("eof")

    def fail_track(self):
        self.fake.end_file("error", file_error="loading failed")

    def fail_next_start(self):
        if self.fake is None:
            self.backend.init_mpv()
        self.fake.__dict__["_fail_next"] = True

    @pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-media-plugin-mpv#38: "
                       "end-file of a new entry before loadfile returns has no uri")
    def test_failed_start_error_carries_uri(self):
        super().test_failed_start_error_carries_uri()


class TestMPVAudioConformance(MPVConformanceDriver, MediaBackendConformanceHarness):
    backend_class = MPVOCPAudioService


class TestMPVVideoConformance(MPVConformanceDriver, MediaBackendConformanceHarness):
    backend_class = MPVOCPVideoService
