#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p storage/tessdata
cd storage/tessdata
for lang in eng deu; do
  curl --fail --silent --show-error --location --retry 2 "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$lang.traineddata" -o "$lang.tmp"
done
shasum -a 256 -c <<'SUM'
19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d  deu.tmp
7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2  eng.tmp
SUM
for lang in eng deu; do mv "$lang.tmp" "$lang.traineddata"; done
