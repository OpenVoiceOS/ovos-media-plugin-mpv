# System requirements
<!-- agent-hint
covers: what the machine needs for mpv playback, the URI schemes, and what the tests cover
source: ovos_plugin_mpv/__init__.py, pyproject.toml, test/
generated: no
verify: python3 docs/check_examples.py
see: configuration.md
-->

This page tells you what the machine needs before the plugin can play a track.

## Example

```bash
mpv --version
```

When this command prints a version, the `mpv` program is on your `PATH`. When the shell reports that it cannot find the command, install mpv first.

## Steps

1. Install the `mpv` program with the package manager of your system.
2. Install the plugin in the Python environment of `ovos-media` or `ovos-audio`. In a container setup, install it in the container of that service.
3. For video, run the service in a session that has a display.

## Reference

| Item | Value | Source |
| :--- | :--- | :--- |
| System program | `mpv` on the `PATH` | `python-mpv-jsonipc` starts it and talks to it over a JSON IPC socket |
| Python dependencies | `ovos-plugin-manager>=3.2.4a2,<4.0.0`, `python-mpv-jsonipc` | `pyproject.toml` |
| URI schemes | `file`, `http`, `https` | `supported_uris()` |
| Seek | yes | `can_seek` of the ovos-media backends |
| Pause | yes | `can_pause` of the ovos-media backends |

The plugin gives mpv no video option. The audio and the video backend run the same code, so mpv decides when to open a window.

### The mpv process

Each backend instance starts its own mpv process. The ovos-media backends start it on the first `load_track` call. The legacy service starts it on the first `play` call. `stop()` ends the process, and the next call of that kind starts another process.

## What the tests cover

The tests in `test/` replace the mpv process with a fake object. They call the mpv property and event handlers and check the result. No test starts a real mpv process, so the tests do not prove that mpv plays a given file or stream.

The fake object in `test/test_conformance.py` models mpv 0.41.0. That file runs the [MediaBackend conformance harness](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/media-backend-conformance.md) of ovoscope on the audio and the video backend.

---
[Home](index.md) · [Configuration →](configuration.md)
