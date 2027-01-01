# 12 calm frames of the German greeting (150-161), slowed 5x with motion interpolation, forth and back = a seamless loop
set -e   # run in a folder with out-de.mp4 (result of arms.py)
S=${1:-out-de.mp4}
ffmpeg -v error -y -i "$S" -vf "select='between(n,150,161)',setpts=N/5/TB,minterpolate=fps=25:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -r 25 -an fw_%03d.png
n=$(ls fw_*.png | wc -l); k=$n; for i in $(seq $((n-1)) -1 2); do k=$((k+1)); cp $(printf fw_%03d.png $i) $(printf fw_%03d.png $k); done
ffmpeg -v error -y -framerate 25 -i fw_%03d.png -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -movflags +faststart -an idle.mp4; rm fw_*.png
