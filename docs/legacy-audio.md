# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice entry point, its config and how it reports playback to ovos-audio
source: pyproject.toml, ovos_plugin_mpv/__init__.py:load_service, ovos_plugin_mpv/__init__.py:OVOSMPVService
generated: no
verify: grep -q '^ovos_mpv = "ovos_plugin_mpv"' pyproject.toml && grep -q "in \[\"mpv\", 'ovos_mpv'\]" ovos_plugin_mpv/__init__.py && grep -q "backends\[b\].get('active', False)" ovos_plugin_mpv/__init__.py && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('docs/legacy-audio.md').read(), re.S)]"
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of ovos-media.

## Example

```json
{
  "Audio": {
    "backends": {
      "mpv": {
        "type": "ovos_mpv",
        "active": true,
        "initial_volume": 100,
        "low_volume": 50
      }
    }
  }
}
```

## Steps

1. Install the plugin in the environment of `ovos-audio`.
2. Add a backend entry with `"type": "ovos_mpv"` (or `"mpv"`) and `"active": true` under the `backends` block that ovos-audio reads.
3. Restart ovos-audio.

## Reference

| Item | Value |
| :--- | :--- |
| Entry-point group | `mycroft.plugin.audioservice` |
| Entry-point name | `ovos_mpv`, which points to the module `ovos_plugin_mpv` |
| Config entry point | `mycroft.plugin.audioservice.config`: `ovos_mpv.config` = `MPVAudioPluginConfig` |
| Loader | `load_service(base_config, bus)` makes one `OVOSMPVService` for each entry in `backends` |
| Accepted `type` values | `mpv`, `ovos_mpv` |
| `active` default | `false`: an entry with no `active` key does not load |
| Keys | `initial_volume` (default `100`), `low_volume` (default `50`) |

`MPVAudioPluginConfig` is the default entry that the plugin offers: `{"mpv": {"type": "ovos_mpv", "active": true}}`.

### How the legacy service reports playback

The legacy class does not use `PlaybackEvent`. It uses the `AudioBackend` callbacks of `ovos-plugin-manager`:

| What happens | Call |
| :--- | :--- |
| Playback starts (`eof-reached` changes to `False`, or `time-pos` changes from no value to a position) | `_track_start_callback(name)` |
| Playback ends by itself | `_track_start_callback(None)`, then `ocp_stop()` |
| mpv sends an `error` event, or playback does not start within 5 seconds | `ocp_error()` |
| Position changes (`time-pos`), at most once in 2 seconds | `ocp_sync_playback(position)` |

Some live streams never report `eof-reached` as `False`, so the first position of a file also counts as the start. mpv can send late positions of the old file after its end or after a switch. These do not count as a start.

The 5-second check runs from a bus message, `ovos.mpv.timeout_check`, so that it does not block the mpv monitor thread. On a `FakeBus` the plugin does not send this message, and no timeout check runs.

---
[← Playback events](events.md) · [Home](index.md) · [Known limits →](limits.md)
