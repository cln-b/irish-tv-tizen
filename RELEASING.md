# Building and packaging

## Build locally

Use Node.js 24.11.0 or newer and Python 3. From the repository root:

```sh
npm ci --prefix apps/rte-player
npm --prefix apps/rte-player test
npm ci --prefix apps/tg4
npm --prefix apps/tg4 test
```

To create the WGTs:

```sh
npm run release -- --apps rte-player tg4
```

Use `--app rte-player` for one app, `--apps rte-player tg4` for several, or leave out the selection to package all three.

Optional source archive can be generated with:

```sh
python3 scripts/package-source.py 
python3 scripts/package-bundle.py # include WGTs
```
