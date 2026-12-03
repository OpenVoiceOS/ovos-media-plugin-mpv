# Configuration
<!-- agent-hint
covers: every config key that the mpv plugin reads, with its default and the line that reads it
source: ovos_plugin_mpv/__init__.py:MPVMediaService.__init__, ovos_plugin_mpv/__init__.py:OVOSMPVService.__init__
generated: no
verify: grep -q "self.config.get('initial_volume', 100)" ovos_plugin_mpv/__init__.py && grep -q "self.config.get('low_volume', 50)" ovos_plugin_mpv/__init__.py && grep -q '^ovos-media-audio-plugin-mpv = ' pyproject.toml && grep -q '^ovos-media-video-plugin-mpv = ' pyproject.toml && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('docs/configuration.md').read(), re.S)]"
see: events.md
-->

This page lists every key that the plugin reads from its config entry, and shows a config for ovos-media that selects mpv for audio and video.

## Example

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
      "mpv": {"module": "ovos-media-video-plugin-mpv"}
    }
  }
}
```

## Steps

1. Put the `media` block in `~/.config/mycroft/mycroft.conf`.
2. Give each entry the `module` key. Its value is the entry-point name from `pyproject.toml`.
3. Name the backend in `preferred_audio_services` or `preferred_video_services`. ovos-media accepts the key of a `*_players` entry, one of its `aliases`, or the entry-point name of the plugin. An entry with no `aliases` gets its key and its `module` value as aliases. Thus `"mpv"` works above only because an entry has the key `mpv`.
4. Restart ovos-media. It reads the `*_players` entries once at start-up.

The ovos-media [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md) describes the `media` block in full.

## Reference

### Entry-point names

| Group | Name | Class |
| :--- | :--- | :--- |
| `opm.media.audio` | `ovos-media-audio-plugin-mpv` | `MPVOCPAudioService` |
| `opm.media.video` | `ovos-media-video-plugin-mpv` | `MPVOCPVideoService` |
| `mycroft.plugin.audioservice` | `ovos_mpv` | module `ovos_plugin_mpv`, see [Legacy ovos-audio](legacy-audio.md) |

### Plugin keys

The audio and the video backend read the same keys. ovos-media passes the whole entry to the plugin, so these keys go in the entry next to `module`.

| Key | Default | Effect | Read at |
| :--- | :--- | :--- | :--- |
| `initial_volume` | `100` | The mpv volume when mpv starts, and after `restore_volume()` | `MPVMediaService.__init__`: `self.config.get('initial_volume', 100)` |
| `low_volume` | `50` | The mpv volume after `lower_volume()`, which ovos-media calls to duck the track under speech | `MPVMediaService.__init__`: `self.config.get('low_volume', 50)` |

The plugin reads no other key. The start-up timeout of 5 seconds (`_seconds_to_error`) is fixed in the code.

---
[← System requirements](requirements.md) · [Home](index.md) · [Playback events →](events.md)
