# ovos-media-plugin-mpv documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

This plugin lets `ovos-media` and `ovos-audio` play files and HTTP streams through mpv.

It supplies 3 backends: `ovos-media-audio-plugin-mpv`, `ovos-media-video-plugin-mpv` and the legacy `ovos_mpv`. To install it, see the [README](../README.md#install).

## Pages

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The `mpv` program, the URI schemes, and what the tests cover |
| [Configuration](configuration.md) | Entry-point names, keys and fixed values |
| [Playback events](events.md) | Which `PlaybackEvent` the ovos-media backends report, and the mpv signal behind each one |
| [Legacy ovos-audio](legacy-audio.md) | Setup and behaviour of the `mycroft.plugin.audioservice` backend |
| [Known limits](limits.md) | What the plugin does not do correctly, or does not do |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
- [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md)
- [Ecosystem](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/ecosystem.md)
