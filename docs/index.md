# ovos-media-plugin-mpv documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

This plugin lets ovos-media and ovos-audio play files and HTTP streams through mpv.

The plugin supplies 3 backends: `ovos-media-audio-plugin-mpv`, `ovos-media-video-plugin-mpv` and the legacy `ovos_mpv`.

## Quickstart

```bash
uv pip install --prerelease=allow ovos-media-plugin-mpv
```

```json
{
  "media": {
    "preferred_audio_services": ["ovos-media-audio-plugin-mpv"]
  }
}
```

ovos-media loads every installed backend plugin, so this config needs no `audio_players` entry. The entry-point name selects the backend.

## Pages

| Page | What you get there |
| :--- | :--- |
| [System requirements](requirements.md) | The `mpv` program, the URI schemes, and what the tests cover |
| [Configuration](configuration.md) | Every key that the plugin reads, with its default and the line that reads it |
| [Playback events](events.md) | Which `PlaybackEvent` the plugin reports, and the mpv signal behind each one |
| [Legacy ovos-audio](legacy-audio.md) | The `mycroft.plugin.audioservice` entry point and its config |
| [Known limits](limits.md) | Limits, with links to the open issues |

## Related pages in ovos-media

- [Playback backends](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backends.md)
- [Backend events](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/backend-events.md)
- [Configuration reference](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/configuration.md)
- [Ecosystem](https://github.com/OpenVoiceOS/ovos-media/blob/dev/docs/ecosystem.md)
