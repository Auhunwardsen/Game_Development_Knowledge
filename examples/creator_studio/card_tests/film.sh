# bash film.sh SCENE.json FILM.json OUT.mp4 [WxH] [fps]   renders the scene with its sound (needs Playwright and ffmpeg)
T=$(mktemp -d); MIX=$T/mix.raw node run.js "$1" "$T/ff" "${4:-960x720}" "$2" && ffmpeg -y -loglevel error -framerate "${5:-60}" -i "$T/ff/%04d.png" -f s16le -ar 48000 -ac 1 -i "$T/mix.raw" -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -shortest "$3"; rm -rf "$T"
