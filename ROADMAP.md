# Roadmap

Direction, not promises. Issues and real-world scripts move items up.

## Next

- [ ] ASS export with a vertical-video safe-area style (single line, bottom
      margin clear of platform UI).
- [ ] `--align rough.srt`: retime script cues against a rough ASR subtitle
      file, keeping the script's exact words.
- [ ] Protected phrases: a `--keep` list of terms that must never be split
      across cues (brand names, numbers with units).

## Later

- [ ] Speaker labels (`主持人：…`) carried into VTT voice tags.
- [ ] Japanese/Korean punctuation and width tuning with native-speaker tests.
- [ ] A small web demo that runs the same code in the browser.

## Non-goals

Speech recognition, translation, and video rendering. koubo-cues stays the
small, offline step between a finished script and an editor.
