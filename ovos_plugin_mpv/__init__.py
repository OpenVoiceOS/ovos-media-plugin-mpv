import threading
import time
from functools import partial
from typing import List, Optional

from ovos_bus_client.message import Message
from ovos_plugin_manager.templates.audio import AudioBackend
from ovos_plugin_manager.templates.media import (
    AudioPlayerBackend, MediaBackend, PlaybackEvent, VideoPlayerBackend)
from ovos_utils.log import LOG
from ovos_utils.fakebus import FakeBus
from python_mpv_jsonipc import MPV


class MPVMediaService(MediaBackend):
    """mpv engine for the ovos-media v2 backends.

    Only physical playback events observed on the mpv process are reported
    upstream via ``self.report`` - no bus state is emitted here, the daemon
    that owns this plugin drives the player state machine off those events.
    """

    can_seek = True
    can_pause = True

    def __init__(self, config, bus=None):
        super().__init__(config, bus)
        self.normal_volume = self.config.get('initial_volume', 100)
        self.low_volume = self.config.get('low_volume', 50)
        self.mpv: Optional[MPV] = None
        self._loaded_uri = None
        # mpv playlist_entry_id -> uri; end-file names the entry that ended,
        # which after a track change is not the one in _loaded_uri
        self._entry_uris = {}
        # held from loadfile until its entry id is stored, so that an end-file
        # of the entry waits for the id
        self._entry_lock = threading.Lock()
        self._seconds_to_error = 5
        self._started = threading.Event()
        # The start timeout belongs to one load. _current_entry is the entry of
        # the last loadfile and _waiting_entry the entry that waits for its
        # start; both are a playlist entry id, or a token when mpv returns no
        # id. _entry_lock guards them and the timer.
        self._current_entry = None
        self._waiting_entry = None
        self._timeout_timer: Optional[threading.Timer] = None

    ###################
    # mpv internals
    def init_mpv(self):
        self.mpv = MPV()
        self._entry_uris.clear()  # a new mpv process numbers entries from 1
        self.mpv.volume = self.normal_volume
        self.mpv.bind_property_observer("eof-reached", self._handle_eof_reached)
        self.mpv.bind_property_observer("pause", self._handle_pause_property)
        self.mpv.bind_event("end-file", self._handle_end_file)
        # TODO - doesnt seem to be called on bad tracks requested?
        self.mpv.bind_event("error", self._handle_mpv_error)

    def _cancel_start_timer(self) -> Optional[threading.Timer]:
        """Clear the start wait. Call with _entry_lock held; cancel the
        returned timer after the lock is released."""
        timer, self._timeout_timer = self._timeout_timer, None
        self._waiting_entry = None
        return timer

    def _check_start_timeout(self, entry):
        """Report an error when the entry of a load did not start in time."""
        with self._entry_lock:
            if self._waiting_entry is None or self._waiting_entry != entry:
                return  # the entry started, ended or was replaced
            self._cancel_start_timer()
            uri = self._entry_uris.get(entry, self._loaded_uri)
        LOG.error(f"time out error! track should have started playing by now,"
                  f" is the uri valid? {uri}")
        self.report_track_end(uri=uri, error="timeout")

    def _handle_eof_reached(self, key, val):
        """Only used to detect playback actually starting (val is False).

        End-of-playback is reported from ``_handle_end_file`` instead - the
        mpv "end-file" event carries the *reason* (eof/stop/error) that
        ``report_track_end`` needs to tell a natural end from an explicit
        ``stop()`` apart.
        """
        LOG.debug(f"MPV EOF event: {key} - {val}")
        # mpv also sends None before a start and after each end-file; the
        # start timer is armed by load_track, so None means nothing here.
        if val is False:
            with self._entry_lock:
                timer = self._cancel_start_timer()
                self._started.set()
            if timer:
                timer.cancel()
            LOG.debug('MPV playback start')
            self.report(PlaybackEvent.TRACK_START, uri=self._loaded_uri)

    def _handle_end_file(self, event_data):
        """Single call site for end-of-track reporting.

        mpv's "end-file" event carries *reason* (eof/stop/error/quit/
        redirect) - map a "error" reason to ``report_track_end``'s
        ``error`` kwarg, otherwise let the base class's explicit-stop flag
        (set by ``stop()``) decide between ``STOPPED`` and ``END_OF_MEDIA``.
        """
        LOG.debug(f"MPV end-file event: {event_data}")
        entry = event_data.get("playlist_entry_id") \
            if isinstance(event_data, dict) else None
        timer = None
        with self._entry_lock:
            # The end-file of an entry that a later loadfile replaced does
            # not touch the start state of the current entry. Without entry
            # ids (an old mpv) each end-file is for the current entry.
            if entry is None or not isinstance(self._current_entry, int) \
                    or entry == self._current_entry:
                timer = self._cancel_start_timer()
                self._started.clear()
        if timer:
            timer.cancel()
        error = None
        if isinstance(event_data, dict) and event_data.get("reason") == "error":
            error = (event_data.get("file_error") or event_data.get("error")
                     or "mpv playback error")
        uri = self._uri_of(event_data)
        if uri is None:
            LOG.debug(f"MPV end-file with no known uri: {event_data}")
            return
        self.report_track_end(uri=uri, error=error)

    def _uri_of(self, event_data) -> Optional[str]:
        if isinstance(event_data, dict) and "playlist_entry_id" in event_data:
            entry_id = event_data["playlist_entry_id"]
            # loadfile replaces the playlist, so every older entry has ended
            # too; an older id is left here when its end-file came before
            # loadfile returned
            with self._entry_lock:
                for stale in [i for i in self._entry_uris if i < entry_id]:
                    del self._entry_uris[stale]
                return self._entry_uris.pop(entry_id, None)
        return self._loaded_uri

    def _handle_pause_property(self, key, val):
        # mpv's own OSC/keyboard bindings can pause/resume outside of our
        # pause()/resume() calls - this observer is the only place that
        # actually knows the physical pause state, so it is the single
        # source of PAUSED/RESUMED reports regardless of who triggered them
        if not self._started.is_set():
            return
        if val:
            self.report(PlaybackEvent.PAUSED, uri=self._loaded_uri)
        else:
            self.report(PlaybackEvent.RESUMED, uri=self._loaded_uri)

    def _handle_mpv_error(self, *args, **kwargs):
        data = args[0] if args else None
        error = kwargs.get("error") or (str(data) if data else "mpv error")
        uri = self._uri_of(data)
        if uri is None:
            LOG.debug(f"MPV error with no known uri: {data}")
            return
        self.report_track_end(uri=uri, error=str(error))

    ############
    # mandatory abstract methods
    def supported_uris(self) -> List[str]:
        """List of supported uri types.

        Returns:
            list: Supported uri's
        """
        return ['file', 'http', 'https']

    def load_track(self, uri: str, metadata: dict = None) -> bool:
        """Load a track for playback via mpv.

        Reports nothing on success or failure, per the base contract - the
        return value is the only signal.
        """
        self.meta = metadata or {}
        self._loaded_uri = uri
        if not self.mpv:
            self.init_mpv()
        self._started.clear()
        with self._entry_lock:
            old_timer = self._cancel_start_timer()
            try:
                entry = self.mpv.command("loadfile", uri)
            except Exception:
                LOG.exception(f"mpv failed to load {uri}")
                entry = None
            else:
                if entry and "playlist_entry_id" in entry:
                    entry = entry["playlist_entry_id"]
                    self._entry_uris[entry] = uri
                else:
                    entry = object()  # an old mpv returns no entry id
                self._current_entry = self._waiting_entry = entry
                self._timeout_timer = threading.Timer(
                    self._seconds_to_error,
                    partial(self._check_start_timeout, entry))
                self._timeout_timer.daemon = True
                self._timeout_timer.start()
        if old_timer:
            old_timer.cancel()
        return entry is not None

    def play(self):
        """ Play the loaded track using mpv. """
        if self.mpv:
            self.mpv.pause = False

    def _stop(self) -> bool:
        """ Stop mpv playback.

        Reports nothing itself - the resulting mpv "end-file" event (see
        ``_handle_end_file``) reports ``PlaybackEvent.STOPPED`` once it
        observes the explicit-stop flag ``stop()`` set.
        """
        with self._entry_lock:
            timer = self._cancel_start_timer()
        if timer:
            timer.cancel()
        if self.mpv:
            try:
                # best-effort: let mpv unload the file and fire its own
                # end-file(reason=stop) before we tear the process down
                self.mpv.command("stop")
            except Exception:
                pass
            self.mpv.terminate()
            self.mpv = None
            return True
        return False

    def pause(self):
        """ Pause mpv playback. """
        if self.mpv:
            self.mpv.pause = True

    def resume(self):
        """ Resume paused playback. """
        if self.mpv:
            self.mpv.pause = False

    def lower_volume(self):
        if self.mpv:
            self.mpv.volume = self.low_volume

    def restore_volume(self):
        if self.mpv:
            self.mpv.volume = self.normal_volume

    def track_info(self):
        """ Extract info of current track. """
        return dict(self.meta)

    def get_track_length(self) -> Optional[int]:
        """Duration in milliseconds, -1 for a stream with no duration,
        None when nothing plays."""
        if not self.mpv:
            return None
        if self.mpv.duration is None:
            return -1
        return int(self.mpv.duration * 1000)

    def get_track_position(self) -> Optional[int]:
        """Position in milliseconds, None when nothing plays."""
        if not self.mpv:
            return None
        return int((self.mpv.time_pos or 0) * 1000)

    def set_track_position(self, milliseconds):
        """
        go to position in milliseconds

          Args:
                milliseconds (int): number of milliseconds of final position
        """
        if self.mpv:
            self.mpv.command("seek", milliseconds / 1000, "absolute")


# --- new ovos-media backends (opm.media.audio / opm.media.video) ------------
class MPVOCPAudioService(MPVMediaService, AudioPlayerBackend):
    """mpv audio backend for the new ovos-media service."""


class MPVOCPVideoService(MPVMediaService, VideoPlayerBackend):
    """mpv video backend for the new ovos-media service."""


# --- legacy ovos-audio service backend (mycroft.plugin.audioservice) --------
class OVOSMPVService(AudioBackend):
    """mpv backend for the legacy ovos-audio service."""

    def __init__(self, config, bus=None, name='ovos_mpv'):
        super(OVOSMPVService, self).__init__(config, bus, name)
        self.meta = {}
        self.normal_volume = self.config.get('initial_volume', 100)
        self.low_volume = self.config.get('low_volume', 50)
        self._playback_time = 0
        self._last_sync = 0
        self.mpv = None
        self._seconds_to_error = 5
        self._started = threading.Event()
        self._time_pos = None  # last time-pos that mpv sent

    ###################
    # mpv internals
    def init_mpv(self):
        self.mpv = MPV()
        self.mpv.volume = self.normal_volume
        self.mpv.bind_property_observer("eof-reached", self.handle_track_eof_status)
        self.mpv.bind_property_observer("time-pos", self.update_playback_time)

        # TODO - doesnt seem to be called on bad tracks requested?
        self.mpv.bind_event("error", self.handle_mpv_error)
        self.bus.on("ovos.mpv.timeout_check", self.check_start_timeout)

    def check_start_timeout(self, message):
        """if playback doesnt start within the configured timeout, assume MPV error happened"""
        self._started.wait(self._seconds_to_error)
        if not self._started.is_set():
            # assume an error/invalid uri
            # self._started should have been set by now!
            LOG.error(f"time out error! track should have started playing by now,"
                      f" is the uri valid? {self._now_playing}")
            self.handle_mpv_error("timeout")

    def _mark_started(self):
        if self._started.is_set():
            return
        self._started.set()
        LOG.debug('MPV playback start')
        if self._track_start_callback:
            self._track_start_callback(self.track_info().get('name', "track"))

    def handle_track_eof_status(self, key, val):
        LOG.debug(f"MPV EOF event: {key} - {val}")
        if val is None and not self._started.is_set():
            # NOTE: a bus event is used otherwise we block the
            # MPV monitor thread with self._started.wait()
            # NOTE2: FakeBus doesnt use real events
            if not isinstance(self.bus, FakeBus):
                self.bus.emit(Message("ovos.mpv.timeout_check"))
            return

        if val is False:
            self._mark_started()
        elif self._started.is_set():
            LOG.debug('MPV playback ended')
            if self._track_start_callback:
                self._track_start_callback(None)
            self._started.clear()
            # natural end-of-media (mpv reached eof on its own, no stop()
            # requested by us) - ocp_stop() is idempotent (no-ops once
            # self._now_playing is None), so it is safe to call here even
            # when stop() already triggered it; this is the only path that
            # reports a *natural* end-of-media upward
            self.ocp_stop()

    def handle_mpv_error(self, *args, **kwargs):
        self.ocp_error()

    def update_playback_time(self, key, val):
        # Some live streams never report eof-reached False, so the first position
        # of a file is a start too. mpv sends None between two files. A value
        # after a value can be a late position of the file before.
        first_position = self._time_pos is None
        self._time_pos = val
        if val is None:
            return
        if first_position:
            self._mark_started()
        self._playback_time = val
        # this message is captured by ovos common play and used to sync the
        # seekbar
        if time.time() - self._last_sync > 2:
            # send event ~ every 2 s
            # the gui seems to lag a lot when sending messages too often,
            # gui expected to keep an internal fake progress bar and sync periodically
            self._last_sync = time.time()
            try:
                self.ocp_sync_playback(self._playback_time)
            except:  # too old OPM version
                self.bus.emit(Message("ovos.common_play.playback_time",
                                      {"position": self._playback_time,
                                       "length": self.get_track_length()}))

    ############
    # mandatory abstract methods
    @property
    def playback_time(self):
        """ in milliseconds """
        return self._playback_time

    def supported_uris(self) -> List[str]:
        """List of supported uri types.

        Returns:
            list: Supported uri's
        """
        return ['file', 'http', 'https']

    def load_track(self, uri, metadata=None):
        self.meta.update(metadata or {})
        super().load_track(uri)

    def play(self, repeat=False):
        """ Play playlist using mpv. """
        if not self._now_playing:
            LOG.debug("play ignored: no track loaded")
            return
        if not self.mpv:
            self.init_mpv()
        self._started.clear()
        self.mpv.play(self._now_playing)

    def stop(self):
        """ Stop mpv playback. """
        if self.mpv:
            self.mpv.terminate()
            self.mpv = None
            return True
        return False

    def pause(self):
        """ Pause mpv playback. """
        if self.mpv:
            self.mpv.pause = True

    def resume(self):
        """ Resume paused playback. """
        if self.mpv:
            self.mpv.pause = False

    def lower_volume(self):
        if self.mpv:
            self.mpv.volume = self.low_volume

    def restore_volume(self):
        if self.mpv:
            self.mpv.volume = self.normal_volume

    def track_info(self):
        """ Extract info of current track. """
        return {"uri": self._now_playing,
                "position": self._playback_time}

    def get_track_length(self):
        """
        getting the duration of the audio in milliseconds
        """
        if self.mpv:
            return (self.mpv.duration or 0) * 1000  # seconds to ms
        return 0

    def get_track_position(self):
        """
        get current position in milliseconds
        """
        if self.mpv:
            return (self.mpv.time_pos or 0) * 1000  # seconds to ms
        return 0

    def set_track_position(self, milliseconds):
        """
        go to position in milliseconds

          Args:
                milliseconds (int): number of milliseconds of final position
        """
        if self.mpv:
            self.mpv.command("seek", milliseconds / 1000, "absolute")

    def seek_forward(self, seconds=1):
        """
        skip X seconds

          Args:
                seconds (int): number of seconds to seek, if negative rewind
        """
        if self.mpv:
            self.mpv.command("seek", seconds)

    def seek_backward(self, seconds=1):
        """
        rewind X seconds

          Args:
                seconds (int): number of seconds to seek, if negative rewind
        """
        if self.mpv:
            self.mpv.command("seek", seconds * -1)


def load_service(base_config, bus):
    backends = base_config.get('backends', [])
    services = [(b, backends[b]) for b in backends
                if backends[b]['type'] in ["mpv", 'ovos_mpv'] and
                backends[b].get('active', False)]
    instances = [OVOSMPVService(s[1], bus, s[0]) for s in services]
    return instances


MPVAudioPluginConfig = {
    "mpv": {
        "type": "ovos_mpv",
        "active": True
    }
}
