# FAQ shorts asset library

Drop files here that every clip may use (music, sound effects, shared B-roll and photos) and run the
sync; they then show up as choices. B-roll and photos for **one** clip go in that clip's own folder,
`asset/<name>/shorts/<id>/broll/` (see the skill).

```
assets/
  music/    background music     .mp3 .wav .m4a .ogg  -> style option `music: "<file name>"`
  sfx/      sound effects        .wav .mp3            -> replaces a built-in effect by name
  broll/    stock / own footage  .mp4 .mov            -> usable in cutaways as broll("<file name>")
  images/   photos for slides    .jpg .jpeg .png .webp -> usable in slides as img("<file name>")
```

Then:

```
python3 -I -X utf8 .claude/skills/faq-shorts/scripts/sync_assets.py
```

The sync normalises music to -14 LUFS, converts images to ~1080 px JPEG and copies everything into
`public/<media>/…` and the shared B-roll folder (both set in the skill's `config.json`), then lists
what is available. Nothing else to edit. Open the `FaqEffects` composition in Studio to compare text effects.

## Naming

- The file name (without extension) is the option name. Use lowercase-with-dashes, e.g.
  `music/upbeat-morning.mp3` -> `music: "upbeat-morning"`.
- Sound effects replace the built-ins when named `whoosh`, `pop`, `ding` or `page-turn`
  (e.g. `sfx/whoosh.wav`). Other names are listed but not used until wired into the code.

## Optional details (music)

Put a JSON file with the same name next to a track to describe it:

```json
{ "credit": "Track — Artist (Source, licence)", "mood": "calm piano", "volume": 0.13 }
```

`volume` is the music level under the voice (0.13 sits it roughly 13-18 dB below speech;
raise it for quieter tracks, lower it for busy ones). Without the file, volume defaults to 0.13.

## Licences and privacy

Only add media you are allowed to use (your own, or a free / paid licence that covers it) and
record the licence in the JSON `credit`. Never add anything showing or naming customers.
Audio and video files in this folder are git-ignored (too large for git); images, JSON and
this README are committed. (Their synced copies in `public/` are git-ignored.)
