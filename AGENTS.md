# AGENTS.md

## Purpose

mpv playback plugin. It supplies an audio and a video backend for ovos-media (MediaBackend v2, `opm.media.audio` and `opm.media.video`) and an audio service for the legacy ovos-audio (`mycroft.plugin.audioservice`).

## Map

| Path | Content |
| :--- | :--- |
| `ovos_plugin_mpv/__init__.py` | `MPVMediaService` (v2 engine), `MPVOCPAudioService`, `MPVOCPVideoService`, legacy `OVOSMPVService`, `load_service`, `MPVAudioPluginConfig` |
| `ovos_plugin_mpv/version.py` | Version block. The release automation writes it. |
| `pyproject.toml` | Metadata and entry points |
| `test/` | Unit tests with a fake mpv object |
| `docs/` | User docs, start at `docs/index.md` |

## Setup and test

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest test/
```

## Rules

- Never edit `version.py`.
- The v2 backends report playback only through `self.report` and `self.report_track_end`. They send no playback state on the bus.
- `stop()` belongs to the base class. Implement `_stop()`.
- `load_track` reports nothing. Its return value is the only signal.
- Docs follow `docs/index.md`. A change to a config key or an event updates `docs/configuration.md` or `docs/events.md` in the same PR.
