# Known limits
<!-- agent-hint
covers: the known limits of the mpv plugin, each with its open issue or its code line
source: ovos_plugin_mpv/__init__.py, gh issue list -R OpenVoiceOS/ovos-media-plugin-mpv
generated: no
verify: grep -q 'return self._entry_uris.pop(entry_id, None)' ovos_plugin_mpv/__init__.py && grep -q 'self.bus.on("ovos.mpv.timeout_check", self.check_start_timeout)' ovos_plugin_mpv/__init__.py && grep -q "return \['file', 'http', 'https'\]" ovos_plugin_mpv/__init__.py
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
| When a track ends before `loadfile` returns its entry id, the `end-file` event has no stored URI. The plugin reports the end with `uri=None`, and ovos-media cannot drop it as stale. | `MPVMediaService._uri_of` | [#38](https://github.com/OpenVoiceOS/ovos-media-plugin-mpv/issues/38) |
| `STOPPED` depends on an `end-file` event that mpv sends between the `stop` command and the end of the process. The code does not wait for it. | `MPVMediaService._stop` | none |
| The plugin accepts only the `file`, `http` and `https` schemes, though mpv plays more. | `supported_uris()` | none |
| The legacy service adds one more bus handler for `ovos.mpv.timeout_check` each time it starts mpv, and it never removes one. | `OVOSMPVService.init_mpv` | none |
| Real playback needs the `mpv` program. The tests use a fake mpv object. | [System requirements](requirements.md) | none |

---
[← Legacy ovos-audio](legacy-audio.md) · [Home](index.md)
