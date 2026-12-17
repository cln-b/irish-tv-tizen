# Irish TV apps for old Samsung TVs

Patched Tizen 2.4 apps for **RTÉ Player**, **Virgin Media Play** and **TG4+**, tested on a Samsung UE40K5500.

<div align="center">
   <picture><img width="640" height="360" src="./screenshot.png" alt="App screenshots"></picture>
</div>

| App | VOD | Live | Sign&#8209;in | Subtitles | Notes | Setup |
| --- | --- | --- | --- | --- | --- | --- |
| <picture><img src="apps/rte-player/src/rte-banner.png" alt="RTÉ Player" style="width:90px;min-width:50px"/></picture> | ✅ | ✅ | ✅* | ✅ | Very slow to load, occasional restart required | [README](apps/rte-player/README.md) |
| <picture><img src="apps/virgin-media-play/src/icon.png" alt="Virgin Media Play" style="width:90px;min-width:50px"/></picture> | ✅ | ✅ | ✅ | ✅ | | [README](apps/virgin-media-play/README.md) |
| <picture><img src="apps/tg4/src/icon.png" alt="TG4+" style="width:90px;min-width:50px"/></picture> | ✅ | ⚠️ | ✅* | ✅ | Sports blocked/Cúla4 unavailable  | [README](apps/tg4/README.md) |

Download the unsigned WGTs from [releases](https://github.com/cln-b/irish-tv-tizen/releases), then import and sign them in Tizen Studio using a Samsung distributor certificate containing your TV's DUID.

This repository includes third-party broadcaster/player frontend code needed by the packaged apps; their original notices and ownership remain applicable. The patches do not bypass DRM or regional restrictions.

## Building

Use Node.js 24.11.0 or newer and Python 3. To build and test TG4+, for example:

```sh
npm ci --prefix apps/tg4
npm --prefix apps/tg4 test
```

To package the build as an unsigned WGT:

```sh
npm run release -- --app tg4
```

## Credits
[TizenTube-old-tizen](https://github.com/numbereleven-a/TizenTube-old-tizen) for the NaCl TLS implementation, RTÉ Player would not work without it.

## AI disclaimer
I do not claim to have personally achieved anything here. Could someone more knowledgable than me do this faster and better without using AI? 100%. These apps have been fully tested and verified by me. Most of the work has been porting javascript to legacy webkit, with the apps themselves largely unchanged.