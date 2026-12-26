# ovos-media-plugin-mpv
<!-- agent-hint
covers: what the plugin does, install, the configuration block with its two keys, links into docs/
source: pyproject.toml, ovos_plugin_mpv/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This plugin plays audio and video for [OpenVoiceOS](https://github.com/OpenVoiceOS) through the [mpv](https://mpv.io) media player. [ovos-media](https://github.com/OpenVoiceOS/ovos-media) loads it as an audio backend and as a video backend. The legacy `ovos-audio` service loads it as an audio service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-mpv
```

The `--prerelease=allow` option is necessary. This package and `ovos-plugin-manager` 3, which it requires, have only prereleases on PyPI. The stable releases of `ovos-core` and `ovos-audio` require an `ovos-plugin-manager` version below 3. Thus use the plugin on an alpha-channel system.

Run the command in the environment of the service that plays media, then restart that service. The plugin controls the `mpv` program, which the Python package does not include. Install `mpv` with the package manager of your system. See [System requirements](docs/requirements.md).

## Configuration

ovos-media loads the two backends with no configuration. To make mpv the preferred player and to set its volumes, put this block in `~/.config/mycroft/mycroft.conf`:

```json
{
  "media": {
    "preferred_audio_services": ["mpv"],
    "preferred_video_services": ["mpv"],
    "audio_players": {
      "mpv": {
        "module": "ovos-media-audio-plugin-mpv",
        "initial_volume": 100,
        "low_volume": 50
      }
    },
    "video_players": {
      "mpv": {
        "module": "ovos-media-video-plugin-mpv",
        "initial_volume": 100,
        "low_volume": 50
      }
    }
  }
}
```

| Key | Default | Effect |
| :--- | :--- | :--- |
| `initial_volume` | `100` | The mpv volume when mpv starts, and after the volume is restored |
| `low_volume` | `50` | The mpv volume while the volume is lowered |

The default `mycroft.conf` of OpenVoiceOS has an `mpv` entry for the legacy service. See [Legacy ovos-audio](docs/legacy-audio.md).

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order of all pages |
| [System requirements](docs/requirements.md) | What the machine needs to play media |
| [Configuration](docs/configuration.md) | Entry-point names, keys and fixed values |
| [Playback events](docs/events.md) | Which playback events the ovos-media backends report, and when |
| [Legacy ovos-audio](docs/legacy-audio.md) | Setup and behaviour with the legacy audio service |
| [Known limits](docs/limits.md) | What the plugin does not do correctly, or does not do |
| [OVOS technical manual: Media Plugins](https://openvoiceos.github.io/beta-technical-manual/media-plugins/) | How this plugin compares with the other playback plugins |

## License

Apache-2.0. See [LICENSE](LICENSE).
