# ovos-media-plugin-mpv
<!-- agent-hint
covers: what the plugin does, install, the smallest working config, links into docs/
source: pyproject.toml, ovos_plugin_mpv/__init__.py
generated: no
verify: grep -q '^ovos-media-audio-plugin-mpv = ' pyproject.toml && grep -q '"module": "ovos-media-audio-plugin-mpv"' README.md && python3 -c "import json,re; [json.loads(b) for b in re.findall(r'\x60\x60\x60json\n(.*?)\x60\x60\x60', open('README.md').read(), re.S)]"
see: docs/index.md
-->

This plugin plays audio and video through the [mpv](https://mpv.io) media player. It controls mpv with `python-mpv-jsonipc`. [ovos-media](https://github.com/OpenVoiceOS/ovos-media) loads it as an audio backend and as a video backend. The legacy `ovos-audio` service loads it as an audio service.

## Install

```bash
uv pip install --prerelease=allow ovos-media-plugin-mpv
```

Real playback needs the `mpv` program on the system. See [System requirements](docs/requirements.md).

## Smallest config

Put this block in `~/.config/mycroft/mycroft.conf`:

```json
{
  "media": {
    "preferred_audio_services": ["mpv"],
    "audio_players": {
      "mpv": {"module": "ovos-media-audio-plugin-mpv"}
    }
  }
}
```

The name `mpv` in `preferred_audio_services` works because the `audio_players` entry has the key `mpv`. Without that entry, use the entry-point name `ovos-media-audio-plugin-mpv`.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order of all pages |
| [System requirements](docs/requirements.md) | What the machine needs for real playback |
| [Configuration](docs/configuration.md) | Every key that the plugin reads, with its default |
| [Playback events](docs/events.md) | Which `PlaybackEvent` the plugin reports, and when |
| [Legacy ovos-audio](docs/legacy-audio.md) | The `mycroft.plugin.audioservice` entry point |
| [Known limits](docs/limits.md) | Limits, with links to the open issues |

## License

Apache-2.0. See [LICENSE](LICENSE).
