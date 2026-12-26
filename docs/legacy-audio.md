# Legacy ovos-audio
<!-- agent-hint
covers: the mycroft.plugin.audioservice entry point, its config and how it reports playback to ovos-audio
source: pyproject.toml, ovos_plugin_mpv/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: limits.md
-->

This page tells you how to use the plugin with the legacy `ovos-audio` service instead of ovos-media.

## Example

The default `mycroft.conf` of OpenVoiceOS has this entry and names it as `default-backend`. You need your own entry only to change a value.

```json
{
  "Audio": {
    "default-backend": "mpv",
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

1. Install `ovos-audio` and the plugin in the same environment, with prereleases allowed:

   ```bash
   uv pip install --prerelease=allow ovos-audio ovos-media-plugin-mpv
   ```

   The stable releases of `ovos-audio` require an `ovos-plugin-manager` version below 3, and this plugin requires version 3.
2. Install the `mpv` program. See [System requirements](requirements.md).
3. Restart ovos-audio.

## Reference

| Item | Value |
| :--- | :--- |
| Entry-point group | `mycroft.plugin.audioservice` |
| Entry-point name | `ovos_mpv`, which points to the module `ovos_plugin_mpv` |
| Default entry | `mycroft.plugin.audioservice.config`: `ovos_mpv.config` = `MPVAudioPluginConfig` |
| Loader | `load_service(base_config, bus)` makes one `OVOSMPVService` for each active mpv entry in `backends` |
| Accepted `type` values | `mpv`, `ovos_mpv` |
| `active` default | `false`: an entry with no `active` key does not load |
| Keys | `initial_volume` (default `100`), `low_volume` (default `50`) |

### How the legacy service reports playback

The legacy class does not use `PlaybackEvent`. It uses the `AudioBackend` calls of `ovos-plugin-manager`:

| What happens | Call |
| :--- | :--- |
| Playback starts (`eof-reached` changes to `False`, or `time-pos` changes from no value to a position) | the track start callback, with the name `track` |
| Playback ends | the track start callback with `None`, then `ocp_stop()` |
| mpv sends an `error` event, or playback does not start within 5 seconds | `ocp_error()` |
| The position changes (`time-pos`), at most once in 2 seconds | `ocp_sync_playback(position)` |

Some live streams never report `eof-reached` as `False`, so the first position of a file also counts as the start. mpv can send late positions of the old file after its end or after a switch. These do not count as a start.

The start check runs from a bus message, `ovos.mpv.timeout_check`, so that it does not block the mpv event thread. On a `FakeBus` the plugin does not send this message, and no start check runs.

---
[← Playback events](events.md) · [Home](index.md) · [Known limits →](limits.md)
