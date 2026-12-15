#!/bin/sh
# 실행한 폴더에서 설치한다. 갱신할 때도 같은 최신 정식판 주소를 쓴다.
set -eu
exec npx skills@1.11.0 add https://github.com/HC-kang/K-STE/releases/latest/download/k-ste.zip --skill k-ste "$@"
