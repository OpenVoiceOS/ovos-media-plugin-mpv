# Playback events
<!-- agent-hint
covers: which PlaybackEvent the ovos-media backends of the plugin report, and the mpv signal behind each one
source: ovos_plugin_mpv/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: legacy-audio.md
-->

This page tells you which `PlaybackEvent` the ovos-media backends of this plugin report, and which mpv signal causes each one. The legacy `ovos_mpv` service uses other calls. See [Legacy ovos-audio](legacy-audio.md).

## Example

A track that plays to its end gives this sequence:

```text
load_track(uri)  -> sends loadfile, returns True; the call reports nothing
                    mpv starts the file and sets eof-reached to False -> TRACK_START
play()           -> sets pause to false; no event when mpv is not paused
                    mpv sends end-file, reason "eof" -> END_OF_MEDIA
```

mpv starts the file on `loadfile`, so `TRACK_START` can come before `play()`.

A track that ovos-media stops gives this sequence:

```text
stop()           -> sends the mpv "stop" command, then ends the mpv process
                    mpv sends end-file, reason "stop" -> STOPPED
```

The `STOPPED` report needs the `end-file` event of mpv before the process ends. The code does not wait for that event.

## How the plugin reports

The backends send no playback state on the message bus. They call `self.report(...)` or `self.report_track_end(...)` of `ovos-plugin-manager`. ovos-media binds a reporter and changes its player state from these calls. The ovos-media page [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md) tells what the daemon does with each event.

`report_track_end(uri, error)` picks the event for the end of a track:

- With an `error`, it reports `ERROR`.
- With no error, after a call to `stop()`, it reports `STOPPED`.
- In all other cases, it reports `END_OF_MEDIA`.

## Reference

| Event | When | mpv signal | Method |
| :--- | :--- | :--- | :--- |
| `TRACK_START` | Playback starts | property `eof-reached` changes to `False` | `_handle_eof_reached` |
| `PAUSED` | mpv pauses after the track started, for any cause, such as `pause()` or a key in the mpv window | property `pause` changes to true | `_handle_pause_property` |
| `RESUMED` | mpv resumes after the track started, for any cause | property `pause` changes to false | `_handle_pause_property` |
| `END_OF_MEDIA` | An entry ends with no stop request and no error | event `end-file`, reason other than `error` | `_handle_end_file` |
| `STOPPED` | An entry ends after `stop()` | event `end-file`, reason other than `error` | `_handle_end_file` |
| `ERROR` | mpv reports a file error; the text is `file_error`, `error` or `mpv playback error` | event `end-file`, reason `error` | `_handle_end_file` |
| `ERROR` | mpv sends an `error` event | event `error` | `_handle_mpv_error` |
| `ERROR` | Playback does not start within 5 seconds after `load_track`; the text is `timeout` | a timer | `_check_start_timeout` |

The reasons other than `error` include `eof`, `stop`, `quit` and `redirect`. A `load_track` that replaces a track which plays thus reports `END_OF_MEDIA` for the old URI.

`load_track` reports nothing about the load itself. It returns `True` or `False`. For the case where it raises an error instead, see [Known limits](limits.md).

### The start timeout

The start timeout belongs to one load. `load_track` starts a 5-second timer for the playlist entry that `loadfile` returns. Each of these cancels the timer:

- The start of the file (`eof-reached` changes to `False`).
- The `end-file` event of that entry.
- The next `load_track`, `stop()` or `shutdown()`.

When the timer fires, the plugin reports `ERROR` only when that entry still waits for its start. The event carries the URI of that load.

An `end-file` of an entry that a later `loadfile` replaced does not change the timer or the started state of the current entry. When mpv returns no entry id from `loadfile`, the plugin applies each `end-file` to the current load.

### Which track an end event names

Each event carries a `uri`. For `end-file`, the plugin reads the `playlist_entry_id` of the event and uses the URI that it stored for that entry. A late `end-file` of a replaced track thus names the replaced track, and ovos-media can drop it. `load_track` holds a lock until it stores the URI, so an `end-file` that comes before `loadfile` returns still names its track.

An entry that `load_track` did not load has no stored URI. An example is a file that mpv adds from a playlist. The plugin reports no end and no error for such an entry. A second `end-file` for an entry also reports nothing.

---
[← Configuration](configuration.md) · [Home](index.md) · [Legacy ovos-audio →](legacy-audio.md)
