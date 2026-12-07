set -eux
# v5 video (D46, 7 Dec 2026): v4 (video/demo.mp4 sha256 de92a195…, 169.2 s) + headline card 0.5–15 s + a 21.8 s segment
# (Docker one-liner, then /approve -> PR #3) cut in at 161.634 s, before the end card. Run off the host:
#   berat --hanya sandbox --segera --dari <folder with these files + v4.mp4 + PNGs from png.py + agg + DejaVu Sans Mono> -- 'bash jalan.sh'
# Inputs: docker-recorded.cast = the real `docker run --rm --network none ghcr.io/aimanmalib/brokensince` (Depot sandbox, image
# docker-image.txt); docker2.cast = same events +0.5 s, 122x10 viewport. sb2.cast = demo.cast of release demo-20261207 in
# aimanmalib/brokensince-sandbox, retimed piecewise (cast s -> scene s): 0->0.2, 0.75->0.5, 71.06->5.9, 73.33->7.0, 74.98->8.3,
# 88.13->10.3, 92.86->11.7, 94.39->12.5 (labelled "shown faster" on screen), 20-row viewport. Voice: suara/*.mp3 (vp, skrip.json).
# PNGs: python3 png.py <folder with png-spec.json> <Inter variable TTF>. Captions also in video/demo.srt (srt.py would drop them).
command -v ffmpeg; ffmpeg -version | head -1
chmod +x agg
TH="1c1a17,fffdf9,1c1a17,e06c75,98c379,e5c07b,a9acff,c678dd,a9acff,fffdf9"
./agg --font-dir . --font-family "DejaVu Sans Mono" --font-size 30 --theme "$TH" --idle-time-limit 60 --fps-cap 30 --last-frame-duration 3.7 docker2.cast d.gif
./agg --font-dir . --font-family "DejaVu Sans Mono" --font-size 26 --theme "$TH" --idle-time-limit 60 --fps-cap 30 --last-frame-duration 2.0 sb2.cast s.gif
ffprobe -v error -show_entries format=duration:stream=width,height -of compact d.gif s.gif | tee $KELUAR/gif.txt
F="-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30"
A="-c:a aac -b:a 192k -ar 48000 -ac 2"
# scene 1: docker (7.9 s)
ffmpeg -v error -y -loop 1 -t 7.9 -i bg1.png -ignore_loop 1 -i d.gif \
 -i c_d1.png -i c_d2.png -i c_d3.png -i c_d4.png -i c_d5.png -filter_complex "\
[1:v]fps=30,scale=1660:-2:flags=lanczos,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=8[t];\
[0:v][t]overlay=130:180:eof_action=repeat[a];\
[a][2:v]overlay=(W-w)/2:1004-h/2:enable='between(t,0.4,1.55)'[b];\
[b][3:v]overlay=(W-w)/2:1004-h/2:enable='between(t,1.58,3.55)'[c];\
[c][4:v]overlay=(W-w)/2:1004-h/2:enable='between(t,3.6,4.8)'[d];\
[d][5:v]overlay=(W-w)/2:1004-h/2:enable='between(t,4.83,6.45)'[e];\
[e][6:v]overlay=(W-w)/2:1004-h/2:enable='between(t,6.49,7.4)',format=yuv420p[v]" \
 -map "[v]" -t 7.9 $F s1.mp4
# scene 2: approval (14.5 s)
ffmpeg -v error -y -loop 1 -t 13.9 -i bg2.png -ignore_loop 1 -i s.gif \
 -i c_l1.png -i c_l2.png -i c_l3.png -i c_l4.png -i c_l5.png -i c_l6.png -i c_l7.png -filter_complex "\
[1:v]fps=30,scale=1660:-2:flags=lanczos,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=8[t];\
[0:v][t]overlay=130:170:eof_action=repeat[a];\
[a][2:v]overlay=(W-w)/2:1004-h/2:enable='between(t,0.3,2.25)'[b];\
[b][3:v]overlay=(W-w)/2:1004-h/2:enable='between(t,2.26,3.6)'[c];\
[c][4:v]overlay=(W-w)/2:1004-h/2:enable='between(t,3.63,4.75)'[d];\
[d][5:v]overlay=(W-w)/2:1004-h/2:enable='between(t,4.78,6.8)'[e];\
[e][6:v]overlay=(W-w)/2:1004-h/2:enable='between(t,6.82,9.55)'[f];\
[f][7:v]overlay=(W-w)/2:1004-h/2:enable='between(t,9.58,11.68)'[g];\
[g][8:v]overlay=(W-w)/2:1004-h/2:enable='between(t,11.7,13.4)',format=yuv420p[v]" \
 -map "[v]" -t 13.9 $F s2.mp4
# segment audio 22.4 s
ffmpeg -v error -y -f lavfi -t 21.8 -i anullsrc=r=48000:cl=stereo -i docker.mp3 -i lulus.mp3 -filter_complex "\
[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=-0.3dB,adelay=400|400[x];\
[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=-0.3dB,adelay=8200|8200[y];\
[0:a][x][y]amix=inputs=3:normalize=0:duration=first[a]" -map "[a]" $A -t 21.8 segA.m4a
ffmpeg -v error -y -i s1.mp4 -i s2.mp4 -i segA.m4a -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[v]" -map "[v]" -map 2:a $F $A -t 21.8 seg.mp4
# main: A = 0..161.6 with headline banner 0.5..15 s, B = 161.6..end
ffmpeg -v error -y -i v4.mp4 -loop 1 -t 15.2 -i ban.png -i seg.mp4 -filter_complex "\
[0:v]split=2[va0][vb0];[0:a]asplit=2[aa0][ab0];\
[1:v]format=rgba,fade=t=in:st=0.5:d=0.4:alpha=1,fade=t=out:st=14.6:d=0.4:alpha=1[bn];\
[va0]trim=0:161.634,setpts=PTS-STARTPTS[va1];[va1][bn]overlay=1160:20:enable='between(t,0.5,15)'[va];\
[aa0]atrim=0:161.634,asetpts=PTS-STARTPTS[aa];\
[vb0]trim=start=161.634,setpts=PTS-STARTPTS[vb];[ab0]atrim=start=161.634,asetpts=PTS-STARTPTS[ab];\
[2:v]setpts=PTS-STARTPTS[vs];[2:a]asetpts=PTS-STARTPTS[as];\
[va][aa][vs][as][vb][ab]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" $F $A mentah.mp4
# two-pass loudnorm -16.5 LUFS, TP -2, LRA 11 (house engine values)
ffmpeg -hide_banner -nostats -i mentah.mp4 -map 0:a:0 -af loudnorm=I=-16.5:TP=-2.0:LRA=11:print_format=json -f null - 2> ln1.txt
python3 - <<'PY' > ln.txt
import json,re
m=re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}",open("ln1.txt").read()); u=json.loads(m[-1])
print("loudnorm=I=-16.5:TP=-2.0:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true,apad"%(u["input_i"],u["input_tp"],u["input_lra"],u["input_thresh"],u["target_offset"]))
PY
cat ln.txt
ffmpeg -v error -y -i mentah.mp4 -map 0:v:0 -map 0:a:0 -c:v copy -af "$(cat ln.txt)" $A -shortest -movflags +faststart $KELUAR/demo-v5.mp4
cp ln1.txt ln.txt seg.mp4 d.gif s.gif $KELUAR/
ffprobe -v error -show_entries format=duration:stream=codec_type,duration -of compact $KELUAR/demo-v5.mp4 | tee $KELUAR/probe.txt
ffmpeg -hide_banner -nostats -i $KELUAR/demo-v5.mp4 -vn -af ebur128=peak=true -f null - 2>&1 | tail -14 > $KELUAR/ebur.txt
ffmpeg -hide_banner -nostats -i $KELUAR/demo-v5.mp4 -vf blackdetect=d=0.1:pix_th=0.10 -an -f null - 2>&1 | grep -i black > $KELUAR/black.txt || true
ffmpeg -hide_banner -nostats -i $KELUAR/demo-v5.mp4 -af silencedetect=noise=-40dB:d=1.5 -vn -f null - 2>&1 | grep silence_ > $KELUAR/silence.txt || true
for t in 1 8 14 15.2 159 161.5 162 165 168 172 176 180 183 183.5 184 186 190; do ffmpeg -v error -y -ss $t -i $KELUAR/demo-v5.mp4 -frames:v 1 -vf scale=960:-1 $KELUAR/f$t.png; done
ls -la $KELUAR
