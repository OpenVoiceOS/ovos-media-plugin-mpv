# Configuration
<!-- agent-hint
covers: the entry-point names, every config key that the plugin reads with its default, and the fixed values
source: ovos_plugin_mpv/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: events.md
-->

This page lists the names that select the plugin, the keys that it reads and the values that you cannot change. It applies to `ovos-media`. For the older service, see [Legacy ovos-audio](legacy-audio.md).

## Example

This block selects mpv for audio and video, and lowers its two volumes:

```json
{
  "media": {
    "preferred_audio_services": ["mpv"],
    "preferred_video_services": ["mpv"],
    "audio_players": {
      "mpv": {
        "module": "ovos-media-audio-plugin-mpv",
        "initial_volume": 80,
        "low_volume": 30
      }
    },
    "video_players": {
      "mpv": {
        "module": "ovos-media-video-plugin-mpv",
        "initial_volume": 80,
        "low_volume": 30
      }
    }
  }
}
```

## Steps

1. Put the `media` block in `~/.config/mycroft/mycroft.conf`.
2. Give each `*_players` entry the `module` key. Its value is an entry-point name from the table below.
3. Name the backend in `preferred_audio_services` or `preferred_video_services`.
4. Restart ovos-media. It reads the `*_players` entries once, at start-up.

ovos-media loads the two backends of this plugin without an entry. You need an entry only to set keys, to change the name of the backend or to disable it. With no entry, `mpv` still works in the preferred lists: ovos-media 4.2.8a1 and later also match the part of the entry-point name after `-plugin-`.

The ovos-media [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md) describes the whole `media` block.

## Reference

### Entry-point names

| Group | Name | Class or module |
| :--- | :--- | :--- |
| `opm.media.audio` | `ovos-media-audio-plugin-mpv` | `MPVOCPAudioService` |
| `opm.media.video` | `ovos-media-video-plugin-mpv` | `MPVOCPVideoService` |
| `mycroft.plugin.audioservice` | `ovos_mpv` | `ovos_plugin_mpv` |

### Plugin keys

The three backends read the same keys. ovos-media gives the whole entry to the plugin, so put these keys next to `module`.

| Key | Default | Effect |
| :--- | :--- | :--- |
| `initial_volume` | `100` | The mpv volume when mpv starts, and after `restore_volume()` |
| `low_volume` | `50` | The mpv volume after `lower_volume()`, which lowers the track under speech |

`lower_volume()` and `restore_volume()` do nothing before the plugin starts mpv and after `stop()`.

### Fixed values

| Value | Seconds | Meaning |
| :--- | :--- | :--- |
| Start timeout | `5` | A load or a play that does not start in this time is an error |
| Position message interval | `2` | The legacy service sends the position at most once in this time |

---
[← System requirements](requirements.md) · [Home](index.md) · [Playback events →](events.md)
