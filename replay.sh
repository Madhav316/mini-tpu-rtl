#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
mkdir -p build
cp -r src/. build/
ln -sfn "$PWD/deps" build/deps
ln -sfn "$PWD/deps" build/base/deps
cd build
bash prove.sh
bash conv.sh
bash run.sh
bash base/run.sh
