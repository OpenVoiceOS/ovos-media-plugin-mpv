# AGENTS.md

## Purpose

mpv playback plugin for OpenVoiceOS. It supplies an audio and a video backend for ovos-media (`opm.media.audio`, `opm.media.video`) and an audio service for the legacy ovos-audio (`mycroft.plugin.audioservice`).

## Map

| Path | Content |
| :--- | :--- |
| `ovos_plugin_mpv/__init__.py` | `MPVMediaService` (ovos-media engine), `MPVOCPAudioService`, `MPVOCPVideoService`, legacy `OVOSMPVService`, `load_service`, `MPVAudioPluginConfig` |
| `ovos_plugin_mpv/version.py` | Version block. The release automation writes it. |
| `pyproject.toml` | Metadata and entry points |
| `test/` | Tests with a fake mpv object |
| `docs/` | User docs. Start at `docs/index.md`. |
| `.github/workflows/` | CI, which calls the reusable workflows of `OpenVoiceOS/gh-automations` |

## Setup and test

`build-tests.yml` and `coverage.yml` install the `test` extra and run pytest on `test/`:

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest test/
```

`lint.yml` runs `ruff check` and `actionlint`. A `ruff` finding does not fail the job. An `actionlint` finding in a workflow file fails it.

Check the docs tables against the code (standard library only):

```bash
python3 docs/check_examples.py
```

Other CI checks: `opm-check.yml` (plugin detection), `license_check.yml`, `pip_audit.yml`, `repo-health.yml`, `release-preview.yml`.

## Rules

- Never edit `version.py`. `release_workflow.yml` writes it on a merge to `dev`.
- The ovos-media backends report playback only through `self.report` and `self.report_track_end`. They send nothing on the bus (`test/test_e2e.py`).
- `stop()` belongs to the base class `MediaBackend`. Implement `_stop()`.
- `load_track` reports nothing about the load. Its return value is the signal.
- The entry-point groups in `pyproject.toml` are tested (`TestEntryPoints` in `test/test_mpv.py`).
- Both ovos-media backends must pass the conformance harness (`test/test_conformance.py`).
- A change to a key, an event or a fixed value updates `docs/`, and `docs/check_examples.py` must exit 0.
