# Building Virgin Media Play

This directory is the Virgin Media Play project root. `upstream/hbbtv/` and `upstream/vendor/` contain the frozen SimpleStream app 1.172.0 / core 1.16.0 inputs; `tv/` contains the TV-specific player modules; `tools/` contains the patcher; `build/tv/` is generated output. Generated app files are not checked in.

Use Node.js 24.11.0 or newer. From `apps/virgin-media-play`:

```sh
npm ci
npm test
```

`npm test` runs the build automatically before the checks. Run `npm run build` on its own when you only need generated app files.

Output: `build/tv`. Public builds always disable LAN diagnostics, the Mac timing proxy and forced-720p experiments. Client-side and Server-side ad insertion is bypassed for both VOD and live stream requests as the TV struggles with ad transitions, and the SSAI-less manifests already carry ad breaks. "Live DASH restarts" for manual quality join the *current edge* rather than seeking to the stale pre-restart playhead.

The app uses MSE by default for live and VOD DASH where `MediaSource.isTypeSupported('video/mp4; codecs="avc1.42E01E, mp4a.40.2"')` succeeds. MP4 ads and native audio takeover remain on AVPlay, which is also the capability fallback. Hidden `vm-live-mse=off` / `vm-vod-mse=off` local-storage values restore the old DASH route for diagnosis. PlayReady init data is manifest-first with WebKit `needkey` bytes as fallback.

To package a public build, run this from the repository root:

```sh
npm run release -- --app virgin-media-play
```

`npm test` rebuilds `build/tv` and runs the regression files under `tests/` with Node’s built-in test runner. The root release command above packages the generated output and validates the WGT archive. `VERSION` is currently `1.2`; the builder reads it when generating `config.xml` and produces manifest version `1.2.0`. After updating upstream code, recheck signing, pairing, VOD, Return, resume, quality changes and actual picture/sound across ads. Syntax checks and advancing native clocks do not establish reliable playback.

Current 1.2 source includes the MSE default, manifest-first PlayReady, stock TAL pickers for MSE with the custom combined panel only for AVPlay/native/VOD, bottom 36px subtitles, the ABR-backed resolution panel, episodic/seasonal **Mark as watched** with real heartbeat removal, the `originalTitle` retention fix, targeted empty-Continue-Watching pruning before Home parsing, and the user-approved inactive wrapping-footer rule. Diffing against `irish-tv-tizen unmodified` removed the speculative wrapping opacity override, the speculative loader-completion helper and the extra first-section guard; the root-cause fixes were retained.

Live multi-period/ad streaming remains unresolved. Subtitle detection/rendering verifies DASH caption cues before advertising a language, handles text and image AVPlay callbacks, renders verified cues itself and persists On/Off. `The 1% Club S3 E7` MPD and `stpp` segment pass offline, and the same programme was confirmed on the TV in build 1.0.2: **Check subtitles** rendered captions and reopening the panel showed **✓ English**. Do not restore automatic native reopens or fresh-stream retries: hardware tests showed repeated content and extra pre-roll pods. Detailed private captures/HARs/certificates are deliberately excluded. See [STATUS.md](../../docs/STATUS.md) and [development.md](../../docs/virgin-media-play/development.md) for the full history.
