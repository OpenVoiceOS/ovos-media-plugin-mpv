# Known limits
<!-- agent-hint
covers: the known limits of the mpv plugin, each with its open issue or its code line
source: ovos_plugin_mpv/__init__.py, gh issue list -R OpenVoiceOS/ovos-media-plugin-mpv
generated: no
verify: grep -q 'self.bus.on("ovos.mpv.timeout_check", self.check_start_timeout)' ovos_plugin_mpv/__init__.py && grep -q "return \['file', 'http', 'https'\]" ovos_plugin_mpv/__init__.py
see: index.md
-->

This page lists the limits of the plugin that a user can meet, and the issue that tracks each one.

## Example

```bash
gh issue list -R OpenVoiceOS/ovos-media-plugin-mpv --state open
```

This command prints the open issues of the repository.

## Limits

| Limit | Where | Issue |
| :--- | :--- | :--- |
| `STOPPED` depends on an `end-file` event that mpv sends between the `stop` command and the end of the process. The code does not wait for it. | `MPVMediaService._stop` | none |
| mpv sends `eof-reached None` near each `end-file`, before or after it. When it comes after, the plugin starts the 5-second start timer, and nothing cancels it. The timer reports `ERROR` with the timeout text for the track that ended, after `stop()` or after a natural end. | `MPVMediaService._handle_eof_reached` | [#42](https://github.com/OpenVoiceOS/ovos-media-plugin-mpv/issues/42) |
| `stop()` just after a track switch can report `TRACK_START` of the new track with no `STOPPED` after it. mpv sends the start of the new track on its event thread, after `loadfile` returns. | `MPVMediaService._handle_eof_reached`, `_stop` | [#43](https://github.com/OpenVoiceOS/ovos-media-plugin-mpv/issues/43) |
| The plugin accepts only the `file`, `http` and `https` schemes, though mpv plays more. | `supported_uris()` | none |
| The legacy service adds one more bus handler for `ovos.mpv.timeout_check` each time it starts mpv, and it never removes one. | `OVOSMPVService.init_mpv` | none |
| Real playback needs the `mpv` program. The tests use a fake mpv object that models mpv 0.41.0. | [System requirements](requirements.md) | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
