# Known limits
<!-- agent-hint
covers: the limits of the plugin that a user can meet
source: ovos_plugin_mpv/__init__.py, test/test_mpv.py
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page lists what the plugin does not do correctly, or does not do. An issue number follows a limit that has an open issue.

## Example

```bash
gh issue list -R OpenVoiceOS/ovos-media-plugin-mpv --state open
```

This command prints the open issues of the repository.

## All backends

| Limit | What you see |
| :--- | :--- |
| Only `file`, `http` and `https` URIs are accepted. | A URI with another scheme does not go to this plugin. |
| The `mpv` program is not on the `PATH`. | The call that starts mpv raises `FileNotFoundError`. It does not return `False`. |
| The mpv process ends by itself, for example after a crash or a quit from its window. | The plugin keeps the dead process until `stop()` runs. In ovos-media, the next `load_track` returns `False`. ovos-media then releases the backend, so a stop request does not reach it. Each later load on that backend fails until you restart ovos-media. In the legacy service, a play request calls `stop()` first and starts another process. A skip to another track does not call `stop()`, so it raises an error. |

## ovos-media backends

| Limit | What you see |
| :--- | :--- |
| Only `eof-reached` changing to `False` counts as a start. | A stream that reports a position but never that value gets `ERROR` with `timeout` after 5 seconds. |
| A URL of a playlist, such as an `.m3u` file, ends with the mpv reason `redirect`. | The plugin reports `END_OF_MEDIA` for the URL, then reports no end for the files in the list. |
| `STOPPED` needs an `end-file` event that mpv sends before the process ends. The code does not wait for it. | The tests use a fake mpv, so they do not show that `STOPPED` always arrives. |
| After a track ends by itself, the mpv process stays. | `get_track_length()` returns `-1` and `get_track_position()` returns `0`, not `None`. |

## Legacy service

| Limit | What you see |
| :--- | :--- |
| The last event of a stopped mpv can arrive after the next load ([#63](https://github.com/OpenVoiceOS/ovos-media-plugin-mpv/issues/63)). | The next track is lost when `load_track` comes soon after `stop`. |
| The position is in seconds, but the length is in milliseconds. | The `ovos.common_play.playback_time` message mixes the two units. |
| The track information has only the URI and the position. | The track name in the start callback is always `track`, and the metadata of `load_track` is not returned. |
| Each start of mpv adds one more handler for `ovos.mpv.timeout_check`. | The handlers stay until ovos-audio stops. |
| An entry in `Audio.backends` has no `type` key. | The loader raises `KeyError`, and no mpv backend loads. |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
