#!/usr/bin/env bash
set -euo pipefail

# Build the RTÉ NaCl TLS helper (ARM NaCl / Mbed TLS 3.6.7).
# Usage: ./build.sh <nacl_sdk_pepper_dir> <mbedtls-3.6.7-dir> <zlib-dir> [--skip-libraries]

if [ "$#" -lt 3 ]; then
  echo "Usage: $0 <nacl_sdk_pepper_dir> <mbedtls-3.6.7-dir> <zlib-dir> [--skip-libraries]" >&2
  exit 2
fi

SDK_ROOT="$(cd "$1" && pwd)"
MBEDTLS_ROOT="$(cd "$2" && pwd)"
ZLIB_ROOT="$(cd "$3" && pwd)"
SKIP_LIBS=0
if [ "${4:-}" = "--skip-libraries" ]; then SKIP_LIBS=1; fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
BUILD_ROOT="$PROJECT_ROOT/build"
OUT_DIR="$PROJECT_ROOT/../widget"

# NaCl SDK layout differs slightly by host; try common locations.
COMPILER_ROOT=""
for d in \
  "$SDK_ROOT/toolchain/mac_arm_newlib/bin" \
  "$SDK_ROOT/toolchain/linux_arm_newlib/bin" \
  "$SDK_ROOT/toolchain/win_arm_newlib/bin" \
  "$SDK_ROOT/toolchain/*arm_newlib/bin"; do
  if [ -x "$d/arm-nacl-gcc" ] || [ -x "$d/arm-nacl-gcc.exe" ]; then
    COMPILER_ROOT="$d"
    break
  fi
done
if [ -z "$COMPILER_ROOT" ]; then
  echo "Could not find arm-nacl toolchain under $SDK_ROOT/toolchain" >&2
  exit 1
fi

CC="$COMPILER_ROOT/arm-nacl-gcc"
CXX="$COMPILER_ROOT/arm-nacl-g++"
AR="$COMPILER_ROOT/arm-nacl-ar"
for tool in "$CC" "$CXX" "$AR"; do
  if [ ! -x "$tool" ] && [ -x "$tool.exe" ]; then
    CC="$CC.exe"; CXX="$CXX.exe"; AR="$AR.exe"; break
  fi
done

mkdir -p "$BUILD_ROOT" "$OUT_DIR"

common=(-O2 -g0 -DNDEBUG -ffunction-sections -fdata-sections)
mbed_flags=("${common[@]}" -std=c99 -Iinclude -Ilibrary "-I$PROJECT_ROOT/src" '-DMBEDTLS_USER_CONFIG_FILE=<mbedtls_user_config.h>')
ppapi_flags=("${common[@]}" -std=gnu++11 -Iinclude -pthread)

compile() {
  local prog="$1"; shift
  "$prog" "$@"
}

if [ "$SKIP_LIBS" -ne 1 ]; then
  echo "Building Mbed TLS library..."
  (
    cd "$MBEDTLS_ROOT"
    objs=()
    for file in library/*.c; do
      base="$(basename "$file" .c)"
      obj="$BUILD_ROOT/mbed-$base.o"
      printf '  CC %s\n' "$file"
      compile "$CC" "${mbed_flags[@]}" -c "$file" -o "$obj"
      objs+=("$obj")
    done
    "$AR" rcs "$BUILD_ROOT/libmbedtls.a" "${objs[@]}"
  )

  echo "Building PPAPI library..."
  (
    cd "$SDK_ROOT"
    objs=()
    for file in src/ppapi_cpp/*.cc; do
      base="$(basename "$file" .cc)"
      obj="$BUILD_ROOT/ppapi-$base.o"
      printf '  CXX %s\n' "$file"
      compile "$CXX" "${ppapi_flags[@]}" -c "$file" -o "$obj"
      objs+=("$obj")
    done
    "$AR" rcs "$BUILD_ROOT/libppapi_cpp.a" "${objs[@]}"
  )
fi

if [ "$SKIP_LIBS" -ne 1 ] || [ ! -f "$BUILD_ROOT/libz.a" ]; then
  echo "Building zlib inflater..."
  (
    cd "$ZLIB_ROOT"
    objs=()
    for name in adler32 crc32 inflate inffast inftrees zutil; do
      obj="$BUILD_ROOT/zlib-$name.o"
      printf '  CC %s.c\n' "$name"
      compile "$CC" "${common[@]}" -std=c99 -I. -c "$name.c" -o "$obj"
      objs+=("$obj")
    done
    "$AR" rcs "$BUILD_ROOT/libz.a" "${objs[@]}"
  )
fi

echo "Embedding CA roots..."
python3 - "$PROJECT_ROOT/ca-roots.pem" "$BUILD_ROOT/ca_roots.h" <<'PY'
import sys
pem = open(sys.argv[1], 'r', encoding='utf-8', newline='').read().replace('\r', '')
lines = pem.split('\n')
with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as out:
    out.write('static const unsigned char ca_roots[] =\n')
    for line in lines:
        escaped = line.replace('\\', '\\\\').replace('"', '\\"')
        out.write('"' + escaped + '\\n"\n')
    out.write(';\n')
PY

echo "Building ARM NaCl client..."
(
  cd "$PROJECT_ROOT"
  client_flags=("${common[@]}" -std=gnu++11 -Wall -Wextra -pthread \
    "-I$SDK_ROOT/include" "-I$MBEDTLS_ROOT/include" "-I$ZLIB_ROOT" \
    -Isrc -Ibuild '-DMBEDTLS_USER_CONFIG_FILE=<mbedtls_user_config.h>')
  compile "$CXX" "${client_flags[@]}" -c src/client.cc -o build/client.o
  compile "$CXX" -pthread -Wl,--gc-sections -s -o "$OUT_DIR/tls-client.nexe" build/client.o -Lbuild -lmbedtls -lz -lppapi_cpp -lppapi
)

cp "$MBEDTLS_ROOT/LICENSE" "$OUT_DIR/LICENSE-MbedTLS.txt"
cp "$SDK_ROOT/NOTICE" "$OUT_DIR/NOTICE-NaCl.txt"
cp "$ZLIB_ROOT/LICENSE" "$OUT_DIR/LICENSE-zlib.txt"
cp "$PROJECT_ROOT/ca-roots.pem" "$OUT_DIR/ca-roots.pem"

echo "Built $OUT_DIR/tls-client.nexe"
