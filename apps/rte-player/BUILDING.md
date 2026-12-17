# Building RTÉ Player

This directory is the RTÉ Player project root. `src/` contains the TV-specific runtime modules and assets, `upstream/vestel/` is the frozen broadcaster frontend, `tools/` contains the staging/build scripts, and `build/tv/` is generated output. Generated app files are not checked in; the release packager consumes the build output directly. The current upstream frontend is **0.170.54075_2**.

## Build

Use Node.js 24.11.0 or newer and Python 3. Run these commands from `apps/rte-player`:

```sh
npm ci
npm test
```

`npm test` runs the build automatically before the checks. Run `npm run build` on its own when you only need generated app files.

The output goes into `build/tv`, with blank public helper settings. `npm run build` uses the Vestel frontend in `upstream/vestel` by default; `vestel` selects that frontend and its device-specific patches, not the output directory. Other profiles can be built by passing their name directly to `tools/build.mjs`. `npm test` builds first and then runs the login Worker, startup and channel-logo regression tests. The CA bundle used by the NaCl helper is stored in `nacl-tls/assets/ca-roots.pem` and copied into the generated widget.

`tools/build.mjs` transpiles the JavaScript to ES5 and applies the upstream code patches. The files in `src/` handle routing, layout, polyfills and older Tizen playback behaviour. Generated JavaScript has JSHint skip comments because Studio’s checker stalls on the large bundles.

## PlayReady on Tizen 2.4

The legacy WebKit EME path only produces a licence challenge when the widget
declares Samsung's DRM privilege:

```xml
<tizen:privilege name="http://developer.samsung.com/privilege/drmplay"/>
```

Without it `webkitGenerateKeyRequest` succeeds but the `webkitkeymessage`
event has empty `message` and `initData`, so Shaka posts a zero-length licence
body and playback stops with media error 3. The privilege is added to the
vestel `config.xml` by `tools/build.mjs`. The licence request itself is left
alone: Shaka reads the challenge and headers straight from the CDM's
`PlayReadyKeyMessage`.

## Update the RTÉ frontend

Capture https://www.rte.ie/rpng-static/ctv/vestel in a browser and export a HAR with response content. Include the public translation dictionary. Keep the HAR outside Git; it may contain account data.

Stage it in a fresh directory and try building it.

```sh
python3 tools/assets.py /path/to/capture.har vestel --output upstream/vestel-next
RTE_UPSTREAM_DIR=upstream/vestel-next npm run build
```

The staging script copies public static assets from the capture and fetches missing chunks from that build’s manifest.

Some patches match exact snippets of minified JavaScript. If a match fails, check what changed upstream and adjust `tools/build.mjs`. Transpilation handles newer syntax, but player and application changes can need new patches.

Test on the TV before replacing the current build. Check sign-in, menus, Return, live channels, box sets, seeking, progress bars and playback after ads. ES5 syntax checks won’t catch native DRM or decoder problems.

Once it works, replace `upstream/vestel` with the new snapshot and rebuild. The generated `config.xml` takes its version from `VERSION`; there is no second checked-in generated app copy to update. Public builds keep the helper URL and key empty.

## Package a release

Run from the repository root:

```sh
npm run release -- --app rte-player
```

After `npm test` has built the app and run its regression checks, this packages `build/tv` into an unsigned WGT and validates the archive.

## What still needs testing

The bundled frontend won’t update itself. RTÉ’s live services and external SDKs can change independently, so future fixes may involve more than rebuilding the JavaScript.

The automated login tests use fake session data. We still need to check that a real signed-in session renews after 24 hours on the TV.

The generated app includes the tested channel-logo fixes and early config/label downloads. Startup remains slow. The failed saved-account Home gate was removed. See [STARTUP.md](../../docs/rte-player/STARTUP.md) for the investigation and test results.
