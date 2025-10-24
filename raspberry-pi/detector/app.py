"""
app.py - Consome RTSP de entrada, detecta faces com Haar Cascade e publica RTSP processado.

Fluxo:
- Abre VideoCapture('rtsp://localhost:8554/live/stream')
- Para cada frame: detecta faces, desenha retângulos, reduz tamanho conforme config
- Envia frames processados para o rtsp-simple-server em rtsp://localhost:8554/processed/stream
  usando ffmpeg via stdin (rawvideo -> libx264 -> RTSP)

Observações:
- Ajuste WIDTH/HEIGHT/FPS conforme a capacidade da Pi
- Reconnect automático em caso de perda do input stream
"""

import cv2
import subprocess
import time
import sys
import os

# Configurações (ajuste conforme sua Pi)
INPUT_RTSP = os.environ.get("INPUT_RTSP", "rtsp://localhost:8554/live/stream")
OUTPUT_RTSP = os.environ.get("OUTPUT_RTSP", "rtsp://localhost:8554/processed/stream")
WIDTH = int(os.environ.get("WIDTH", 480))   # tamanho de saída para reduzir carga
HEIGHT = int(os.environ.get("HEIGHT", 270))
FPS = int(os.environ.get("FPS", 10))
FFMPEG_BIN = "ffmpeg"
CASCADE_PATH = "/app/haar/haarcascade_frontalface_default.xml"

# Carrega Haar cascade
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
if face_cascade.empty():
    print("Erro ao carregar Haar cascade. Verifique o caminho:", CASCADE_PATH)
    sys.exit(1)

def start_ffmpeg_process(width, height, fps, output_url):
    cmd = [
        FFMPEG_BIN,
        '-y',
        '-f', 'rawvideo',
        '-pix_fmt', 'bgr24',
        '-s', f'{width}x{height}',
        '-r', str(fps),
        '-i', '-',                       # stdin
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-tune', 'zerolatency',
        '-pix_fmt', 'yuv420p',
        '-f', 'rtsp',
        output_url
    ]
    print("Iniciando ffmpeg para output:", ' '.join(cmd))
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)

def open_capture(rtsp_url):
    print("Tentando abrir captura:", rtsp_url)
    cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
    # Ajustes de timeout: read tries
    # Retorna cap mesmo que não aberto (tratamos fora)
    return cap

def process_loop():
    retry_delay = 3
    while True:
        cap = open_capture(INPUT_RTSP)
        if not cap.isOpened():
            print(f"Não foi possível abrir {INPUT_RTSP}. Tentando novamente em {retry_delay}s...")
            time.sleep(retry_delay)
            continue

        # Inicia ffmpeg consumer para publicar processed/stream
        ffmpeg_proc = start_ffmpeg_process(WIDTH, HEIGHT, FPS, OUTPUT_RTSP)
        try:
            last_frame_time = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("Frame não recebido (input desconectado). Reconectando...")
                    break

                # Redimensiona frame para reduzir carga
                frame = cv2.resize(frame, (WIDTH, HEIGHT))

                # Convert para gray e detect faces
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30,30))

                # Desenha retângulos
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

                # Controle de FPS simples
                now = time.time()
                elapsed = now - last_frame_time
                if elapsed < 1.0 / FPS:
                    time.sleep(max(0, (1.0 / FPS) - elapsed))
                last_frame_time = time.time()

                # Escreve frame para stdin do ffmpeg (raw BGR)
                try:
                    ffmpeg_proc.stdin.write(frame.tobytes())
                except BrokenPipeError:
                    print("ffmpeg fechou pipe. Reiniciando ffmpeg.")
                    break
        finally:
            try:
                cap.release()
            except Exception:
                pass
            try:
                if ffmpeg_proc and ffmpeg_proc.stdin:
                    ffmpeg_proc.stdin.close()
                ffmpeg_proc.terminate()
            except Exception:
                pass

        print(f"Reconectando ao input em {retry_delay}s...")
        time.sleep(retry_delay)

if __name__ == "__main__":
    print("Detector iniciado. INPUT:", INPUT_RTSP, " OUTPUT:", OUTPUT_RTSP)
    process_loop()
