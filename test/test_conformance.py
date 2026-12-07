"""MediaBackend v2 conformance: ovoscope's harness against the mpv backends."""
import itertools
import threading
from unittest.mock import MagicMock, patch

import pytest
from ovos_plugin_manager.templates.media import PlaybackEvent
from ovoscope.media_backend import MediaBackendConformanceHarness

import ovos_plugin_mpv
from ovos_plugin_mpv import MPVOCPAudioService, MPVOCPVideoService

XFAIL_42 = "OpenVoiceOS/ovos-media-plugin-mpv#42: a late ERROR 'timeout' for a track that already ended"


class FakeMPV(MagicMock):
    """The MagicMock that the other tests patch in for ``MPV``, extended to
    call the bound observers as a real mpv 0.41.0 does. mpv sends
    ``eof-reached None`` before or after an ``end-file``; the fake sends it
    after, the order that starts the start timer of the plugin.

    mpv starts a file on ``loadfile`` alone and sends its events after the
    command returns, on its event thread. The fake holds those events until
    ``deliver()``, so a call between ``loadfile`` and the events is possible.
    """

    def __init__(self, *args, fail_next=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.__dict__.update(
            _observers={}, _events={}, _ids=itertools.count(1), _held=[],
            _threads=[], _entry=None, _started=False, _fail_next=fail_next,
            _pause=False)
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

    def deliver(self):
        """Send the held events, in order, and wait for the event thread."""
        while self._held:
            self._held.pop(0)()
        while self._threads:
            self._threads.pop(0).join()

    def start_file(self, entry):
        self.__dict__["_started"] = True
        self._observers["eof-reached"]("eof-reached", False)

    def end_file(self, reason, entry=None, **data):
        entry = entry or self._entry
        was_started = self._started
        self.__dict__["_started"] = False
        self._events["end-file"]({"event": "end-file", "reason": reason,
                                  "playlist_entry_id": entry, **data})
        if was_started:
            self._observers["eof-reached"]("eof-reached", None)

    def _fail_load(self, entry):
        while self._held:  # not deliver(): it joins this thread
            self._held.pop(0)()
        self.end_file("error", entry, file_error="unrecognized file format")

    def _command(self, name, *args):
        if name == "loadfile":
            old = self._entry
            if old:  # loadfile replaces the playing entry
                self._held.append(lambda: self.end_file("stop", old))
            entry = next(self._ids)
            self.__dict__["_entry"] = entry
            if self._fail_next:
                # mpv can send end-file of the new entry before the reply: the
                # event thread runs while loadfile has not returned yet
                self.__dict__.update(_fail_next=False, _entry=None)
                thread = threading.Thread(target=self._fail_load, args=(entry,))
                thread.start()
                thread.join(0.05)  # it either finishes or waits for the entry id
                self._threads.append(thread)
            else:
                self._held.append(lambda: self.start_file(entry))
            return {"playlist_entry_id": entry}
        if name == "stop" and self._entry:
            # the end-file of a stop comes after the command returns too
            entry, self.__dict__["_entry"] = self._entry, None
            self._held.append(lambda: self.end_file("stop", entry))


class MPVConformanceDriver:
    SUPPORTS_FAILED_START = True
    CHECK_FAILED_START_ORDER = True
    CHECK_STOP_BEFORE_START = True
    CHECK_STOP_WHILE_PAUSED = True
    CHECK_FAILED_START_WHILE_PLAYING = True
    REQUIRE_PAUSED = True
    CHECK_RESUME_NO_TRACK_START = True
    backend_class = None
    event_timeout = 1.0  # the fake sends every event before settle() returns

    def make_backend(self):
        self.fake = None
        self.fail_next = False
        self.timers = []
        driver = self

        def make_fake():
            self.fake = FakeMPV(fail_next=self.fail_next)
            self.fail_next = False
            return self.fake

        class FakeTimer:
            def __init__(self, interval, function):
                self.function = function

            def start(self):
                driver.timers.append(self)

            def cancel(self):
                if self in driver.timers:
                    driver.timers.remove(self)

        for patcher in (patch.object(ovos_plugin_mpv, "MPV", side_effect=make_fake),
                        patch.object(ovos_plugin_mpv.threading, "Timer", FakeTimer)):
            patcher.start()
            self.addCleanup(patcher.stop)
        return self.backend_class({})

    def settle(self):
        # the held mpv events, then the start timeout timers with no wait
        if self.fake:
            self.fake.deliver()
        while self.timers:
            self.timers.pop(0).function()

    def start(self, uri):
        # mpv sends the start after loadfile returns, on its event thread
        mark = self.recorder.mark()
        self.assertTrue(self.backend.load_track(uri))
        self.backend.play()
        self.fake.deliver()
        self.wait_event(PlaybackEvent.TRACK_START, mark)
        return mark

    def hold_next_start(self):
        """The fake holds the events of a started file until ``deliver()``."""

    def release_start(self):
        self.fake.deliver()

    def finish_track(self):
        self.fake.end_file("eof")

    def fail_track(self):
        self.fake.end_file("error", file_error="loading failed")

    def fail_next_start(self):
        if self.fake:
            self.fake.__dict__["_fail_next"] = True
        else:
            self.fail_next = True

    @pytest.mark.xfail(strict=True, reason=XFAIL_42)
    def test_stop_reports_only_stopped(self):
        super().test_stop_reports_only_stopped()

    @pytest.mark.xfail(strict=True, reason=XFAIL_42)
    def test_stop_while_paused_reports_only_stopped(self):
        super().test_stop_while_paused_reports_only_stopped()

    @pytest.mark.xfail(strict=True, reason=XFAIL_42)
    def test_stop_before_track_start_reports_only_stopped(self):
        super().test_stop_before_track_start_reports_only_stopped()

    # The template stops the late start with a second _stop(), and this plugin
    # reports STOPPED for each call; the timeout ERROR of 42 comes after.
    @pytest.mark.xfail(strict=True, reason=XFAIL_42)
    def test_stop_during_track_switch_reports_only_stopped(self):
        super().test_stop_during_track_switch_reports_only_stopped()

    @pytest.mark.xfail(strict=True, reason=XFAIL_42)
    def test_no_timeout_error_after_natural_end(self):
        self.start(self.uri_a)
        mark = self.recorder.mark()
        self.finish_track()
        self.settle()
        errors = [d for e, d in self.recorder.since(mark) if e is PlaybackEvent.ERROR]
        self.assertEqual(errors, [])

    def test_stop_after_switch_reports_stopped_for_the_new_track(self):
        self.start(self.uri_a)
        self.assertTrue(self.backend.load_track(self.uri_b))
        self.backend.play()
        mark = self.recorder.mark()
        self.backend.stop()  # the start of uri_b is still held in mpv
        self.settle()
        events = self.recorder.since(mark)
        names = [e for e, _ in events]
        self.assertNotIn(PlaybackEvent.TRACK_START, names, self._describe(events))
        self.assertIn((PlaybackEvent.STOPPED, self.uri_b),
                      [(e, d.get("uri")) for e, d in events if e is PlaybackEvent.STOPPED],
                      self._describe(events))

    # The ERROR 'timeout' of 42 also follows here; like the test above, this
    # test does not assert on it.
    def test_stop_after_switch_with_late_helper_reports_stopped(self):
        self.start(self.uri_a)
        self.assertTrue(self.backend.load_track(self.uri_b))
        self.backend.play()
        release = threading.Event()
        helper = self.backend._stop_late_start
        self.backend._stop_late_start = lambda play: release.wait(5) and helper(play)

        def release_helper():
            release.set()
            if self.backend._late_stop:
                self.backend._late_stop.join(5)

        self.addCleanup(release_helper)
        mark = self.recorder.mark()
        self.backend.stop()  # the start of uri_b is still held in mpv
        self.settle()  # the end of uri_b comes while the helper waits
        release_helper()
        events = [(e, d.get("uri")) for e, d in self.recorder.since(mark)]
        self.assertIn((PlaybackEvent.STOPPED, self.uri_a), events)
        self.assertIn((PlaybackEvent.STOPPED, self.uri_b), events)
        self.assertNotIn(PlaybackEvent.END_OF_MEDIA, [e for e, _ in events], events)


class TestMPVAudioConformance(MPVConformanceDriver, MediaBackendConformanceHarness):
    backend_class = MPVOCPAudioService


class TestMPVVideoConformance(MPVConformanceDriver, MediaBackendConformanceHarness):
    backend_class = MPVOCPVideoService
