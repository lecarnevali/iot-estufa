import imageio_ffmpeg, subprocess, re
from PIL import Image
f = imageio_ffmpeg.get_ffmpeg_exe(); from pathlib import Path
V = str(Path(__file__).resolve().parents[2]) + "/"  # pasta da apresentação
saida = V + "video/grafana-navegacao.mp4"
log = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"^([\d.]+) (.*)$", open("log.txt").read(), re.M)]
q = lambda p: next(t for t, m in log if m.startswith(p))
ini = q("inicio") - 0.2
vf = f"fps=30,trim=start={ini:.2f},setpts=PTS-STARTPTS,scale=1280:720:flags=lanczos,setsar=1"
subprocess.run([f, "-y", "-i", "vid/raw.webm", "-an", "-vf", vf, "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-crf", "18", saida], check=True, capture_output=True)
r = subprocess.run([f, "-i", saida], capture_output=True, text=True)
print([l.strip() for l in r.stderr.splitlines() if "Duration" in l or "Stream" in l])
marcos = ["inicio", "graficos", "cursor pico", "arrastando", "zoom feito", "cursor minimo", "cursor peltier", "cursor ventoinhas", "umidades", "fim"]
tempos = [q(m) - ini + (0.9 if m in ("inicio", "graficos", "fim") else 0.1) for m in marcos]
print([round(t, 1) for t in tempos])
quadros = []
for i, t in enumerate(tempos):
    subprocess.run([f, "-y", "-ss", f"{t}", "-i", saida, "-frames:v", "1", "-q:v", "3", f"r{i}.jpg"], check=True, capture_output=True)
    quadros.append(Image.open(f"r{i}.jpg").resize((640, 360)))
folha = Image.new("RGB", (640 * 3 + 20, 360 * 4 + 30), "white")
for i, qd in enumerate(quadros):
    folha.paste(qd, ((i % 3) * 650, (i // 3) * 370))
folha.save("folha.jpg", quality=85)
subprocess.run([f, "-y", "-ss", f"{q('graficos') - ini + 0.9}", "-i", saida, "-frames:v", "1", "-q:v", "2", V + "img/grafana-navegacao-poster.jpg"], check=True, capture_output=True)
