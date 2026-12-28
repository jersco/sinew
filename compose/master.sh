#!/bin/sh
# master.sh IN.wav OUT.wav [LUFS]: one fixed gain and a soft peak limiter, so quiet parts stay quiet and the build-up survives
L=$(ffmpeg -hide_banner -nostats -i "$1" -af ebur128 -f null - 2>&1 | awk '/I:/{v=$2} END{print v}'); G=$(echo "${3:--17} - ($L)" | bc)
ffmpeg -v error -y -i "$1" -af "aresample=192000,volume=${G}dB,alimiter=limit=0.84:attack=4:release=90:level=0,aresample=48000" -c:a pcm_s16le "$2"; echo "$1: $L LUFS, gain $G dB"
