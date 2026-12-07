# Playback events
<!-- agent-hint
covers: which PlaybackEvent the mpv backends report, and the mpv signal behind each one
source: ovos_plugin_mpv/__init__.py:MPVMediaService
generated: no
verify: grep -q 'self.report(PlaybackEvent.TRACK_START, uri=self._loaded_uri)' ovos_plugin_mpv/__init__.py && grep -q 'self.report(PlaybackEvent.PAUSED, uri=self._loaded_uri)' ovos_plugin_mpv/__init__.py && grep -q 'self.report(PlaybackEvent.RESUMED, uri=self._loaded_uri)' ovos_plugin_mpv/__init__.py && grep -q 'bind_event("end-file", self._handle_end_file)' ovos_plugin_mpv/__init__.py && grep -q 'self._seconds_to_error = 5' ovos_plugin_mpv/__init__.py && grep -q 'partial(self._check_start_timeout, entry)' ovos_plugin_mpv/__init__.py
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the ovos-media backends of this plugin report, and which mpv signal causes each one. The legacy `ovos_mpv` service uses other callbacks; see [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> sends loadfile, returns True; the call itself reports nothing
                    mpv starts the file and sets eof-reached to False -> TRACK_START(uri)
play()           -> sets pause to false; no event when mpv is not paused
                    mpv sends end-file, reason "eof" -> END_OF_MEDIA(uri)
```

`TRACK_START` thus comes after `load_track` and can come before `play()`.

A track that ovos-media stops gives this sequence:

```text
stop()           -> sends the mpv "stop" command, then ends the mpv process
                    mpv sends end-file, reason "stop" -> STOPPED(uri)
```

The `STOPPED` report depends on the `end-file` event that mpv sends before the process ends. The code does not wait for that event. The tests feed the event by hand, so they do not prove the order with a real mpv process.

## How the plugin reports

The plugin never sends playback state on the message bus. It calls `self.report(...)` or `self.report_track_end(...)` from `ovos-plugin-manager`. ovos-media binds a reporter and drives its own state machine from these calls. The ovos-media page [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md) tells what the daemon does with each event.

`report_track_end(uri, error)` picks the event for the end of a track:

- With an `error`, it reports `ERROR`.
- With no error, after a call to `stop()`, it reports `STOPPED`.
- In all other cases, it reports `END_OF_MEDIA`.

## Reference

| Event | When | mpv signal | Code |
| :--- | :--- | :--- | :--- |
| `TRACK_START` | Playback starts | property `eof-reached` changes to `False` | `_handle_eof_reached` |
| `PAUSED` | mpv pauses after the track started, for any cause: `pause()`, a key in the mpv window, or another client | property `pause` changes to true | `_handle_pause_property` |
| `RESUMED` | mpv resumes after the track started, for any cause | property `pause` changes to false | `_handle_pause_property` |
| `END_OF_MEDIA` | The track ends with no stop request and no error | event `end-file`, reason other than `error` | `_handle_end_file` |
| `STOPPED` | The track ends after `stop()` | event `end-file`, reason other than `error` | `_handle_end_file` |
| `ERROR` | mpv reports a file error | event `end-file`, reason `error`; the payload is `file_error`, `error` or `"mpv playback error"` | `_handle_end_file` |
| `ERROR` | mpv sends an `error` event | event `error` | `_handle_mpv_error` |
| `ERROR` | Playback does not start within 5 seconds after `load_track` | a timer | `_check_start_timeout`, payload `"timeout"` |

`load_track` reports nothing. Its return value (`True` or `False`) is the only signal of a load.

### The start timeout

The start timeout belongs to one load. `load_track` starts a 5-second timer for the playlist entry that `loadfile` returns. These cancel the timer:

- The start of that entry (`eof-reached` changes to `False`).
- The `end-file` event of that entry.
- The next `load_track`, `stop()` or `shutdown()`.

When the timer fires, the plugin reports `ERROR` only if that entry still waits for its start. The `uri` of the event is the URI of that load. mpv also sets `eof-reached` to `None` before a start and after each `end-file`; this value starts no timer.

An `end-file` of an entry that a later `loadfile` replaced reports the end of that entry and changes nothing else: the timer and the started state of the current entry stay. When mpv returns no entry id from `loadfile`, the plugin applies each `end-file` to the current load.

### Which track an end event names

Each event carries a `uri`. For `end-file`, the plugin reads the `playlist_entry_id` of the event and returns the URI that it stored for that entry when `loadfile` returned. Thus a late `end-file` of a replaced track names the replaced track, and ovos-media can drop it as stale. `load_track` holds a lock from `loadfile` until it stores the URI, and the `end-file` handler waits for that lock, so an `end-file` that comes before `loadfile` returns still names its track. An entry that `load_track` did not load, such as an entry that mpv adds when it expands a playlist file, has no stored URI. The plugin reports no end and no error for that entry. An entry that already ended has no stored URI too, so a second `end-file` for it reports nothing.

---
[← Configuration](configuration.md) · [Home](index.md) · [Legacy ovos-audio →](legacy-audio.md)
