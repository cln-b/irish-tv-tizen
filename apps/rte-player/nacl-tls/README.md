The TV's WebKit rejects the certificate chain for `vod.rte.ie` and `live.rte.ie`, so content fails with error 1002. To get around this, JS sends requests for those two hosts specifically to a NaCl module that does TLS with Mbed TLS and its own CA roots.

`tls-bootstrap.js` creates a single offscreen 1x1 embed (`#tls-module`) and installs the transport once (don't use a `display:none` container, or the plugin will not start). `tls-transport.js` wraps XHR for the specified hosts, and `fetch.js` then binds to the patched XHR. The other files are vendored from TizenTube Legacy, and `build.mjs` copies them into `build/tv` ahead of `fetch.js`.

The CA bundle source is `assets/ca-roots.pem`, following the layout used by TizenTube Legacy. Both the native build and widget build use this file. The generated widget includes it as `ca-roots.pem`; there is no separate copy to maintain under `src/`. The built binary and JS transport are in `../src/`.

If the NaCl module crashes, fails to start, or cannot send a request, the app creates a fresh one instead of giving up. It can retry up to 12 times. Requests that have not received any data are moved to the new module; partially received requests are failed once so Shaka can retry them cleanly. Logs record restart and ready events without URLs or secrets, and diagnostics expose restart/recovery state.

## Building

You need the NaCl SDK pepper toolchain, Mbed TLS 3.6.7 and zlib 1.3.1:

    ./build.sh <nacl-sdk>/pepper_<ver> <mbedtls-3.6.7> <zlib-1.3.1>

This writes `../src/tls-client.nexe` and refreshes the CA header and licence files. `assets/ca-roots.pem` is compiled into the binary. `tls-client.nmf` is fixed.
