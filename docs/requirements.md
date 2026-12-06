# System requirements
<!-- agent-hint
covers: what the machine needs for real mpv playback, the URI schemes, and what the tests cover
source: ovos_plugin_mpv/__init__.py:MPVMediaService.supported_uris, pyproject.toml
generated: no
verify: grep -q "return \['file', 'http', 'https'\]" ovos_plugin_mpv/__init__.py && grep -q '"python-mpv-jsonipc"' pyproject.toml && grep -q 'ovos-plugin-manager>=3.1.0a1' pyproject.toml
see: configuration.md
-->

This page tells you what the machine needs before the plugin can play a track.

## Example

```bash
mpv --version
```

When this command prints a version, the plugin can start mpv. When the shell reports `command not found`, install mpv from the package manager of your system first.

## Steps

1. Install the `mpv` program. The Python package does not supply it. Real playback needs it.
2. Install the plugin in the same Python environment as ovos-media or ovos-audio. In a container setup, install it in the container that runs the media service.
3. For video, run the service in a session that has a display. mpv opens its own window.

## Reference

| Item | Value | Source |
| :--- | :--- | :--- |
| System program | `mpv` | `python-mpv-jsonipc` starts mpv and talks to it over a JSON IPC socket |
| Python dependencies | `ovos-plugin-manager>=3.1.0a1,<4.0.0`, `python-mpv-jsonipc` | `pyproject.toml` |
| URI schemes | `file`, `http`, `https` | `supported_uris()` |
| Seek | yes (`can_seek = True`) | `MPVMediaService` |
| Pause | yes (`can_pause = True`) | `MPVMediaService` |

The plugin starts one mpv process on the first `load_track` call. `stop()` ends the process. The next `load_track` call starts a fresh one.

## What the tests cover

The tests in `test/` replace the mpv process with a fake object. They drive the mpv property and event callbacks by hand and check the events that the plugin reports. No test starts a real mpv process, so the tests do not prove that mpv plays a given file or stream.

The fake mpv object models mpv 0.41.0: mpv starts a file on `loadfile`, sends `end-file` and the start of the next file on its event thread after the command returns, and sends `eof-reached None` near each `end-file` of a started file, before or after it. The fake sends it after the `end-file`, the order that starts the start timer of the plugin.

`test/test_conformance.py` runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope on the audio and the video backend.

---
[Home](index.md) · [Configuration →](configuration.md)
