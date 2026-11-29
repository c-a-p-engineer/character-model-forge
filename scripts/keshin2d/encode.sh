#!/usr/bin/env bash
# Encode a validated 30 fps frame sequence, optionally with its timed VOICEVOX WAV.
set -euo pipefail
frames=${1:?Usage: encode.sh FRAME_DIR OUTPUT.mp4 [VOICE_WAV]}
output=${2:?Specify the output MP4}
video='format=yuv420p'
audio=()
if [[ -n ${3:-} ]]; then
  audio=(-i "$3" -map 0:v:0 -map 1:a:0 -af 'adelay=5000:all=1,apad' -c:a aac -b:a 128k -shortest)
  font=${JP_FONT:-/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc}
  video="pad=iw:ih+26:0:0:white,drawtext=fontfile=${font}:text='VOICEVOX\:ずんだもん':fontsize=17:fontcolor=0x42344C:x=(w-tw)/2:y=h-22,format=yuv420p"
fi
ffmpeg -hide_banner -loglevel error -n -framerate 30 -i "$frames/%05d.png" \
  "${audio[@]}" -vf "$video" -c:v libx264 -crf 18 -movflags +faststart "$output"
ffmpeg -hide_banner -loglevel error -xerror -i "$output" -f null -
ffprobe -v error -show_entries format=duration:stream=codec_name,codec_type,nb_frames,width,height,r_frame_rate \
  -of json "$output"
