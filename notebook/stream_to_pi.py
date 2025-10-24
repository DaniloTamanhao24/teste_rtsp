"""
stream_to_pi.py
Captura webcam local e envia para Raspberry Pi via RTSP usando ffmpeg.

Uso:
    python stream_to_pi.py --pi-ip 192.168.200.214 --mount live/stream

Requisitos:
    - ffmpeg instalado no notebook e disponível no PATH.
    - Substituir o input device conforme sistema operacional.
"""

import argparse
import platform
import shlex
import subprocess

def build_ffmpeg_cmd(pi_ip, mount, width=640, height=360, fps=15, preset="ultrafast"):
    # Escolha do input dependendo do SO
    system = platform.system()
    if system == "Windows":
        # listar dispositivos: ffmpeg -list_devices true -f dshow -i dummy
        video_input = 'video="Integrated Camera"'  # altere para o nome do seu dispositivo
        input_fmt = f'-f dshow -i {video_input}'
    elif system == "Darwin":
        # macOS: listar com ffmpeg -f avfoundation -list_devices true -i ""
        input_fmt = f'-f avfoundation -framerate {fps} -i "0"'
    else:
        # Linux (v4l2)
        input_fmt = f'-f v4l2 -framerate {fps} -video_size {width}x{height} -i /dev/video0'

    # saída RTSP para o rtsp-simple-server rodando na Pi
    rtsp_url = f'rtsp://{pi_ip}:8554/{mount}'

    # comando ffmpeg (usa libx264 com low-latency/tune zerolatency)
    cmd = (
        f'ffmpeg {input_fmt} '
        f'-s {width}x{height} -r {fps} '
        '-vcodec libx264 -preset {preset} -tune zerolatency '
        '-pix_fmt yuv420p -f rtsp '
        f'"{rtsp_url}"'
    )
    # Ajuste final string format
    cmd = cmd.format(preset=preset)
    return cmd

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pi-ip', required=True, help='IP da Raspberry Pi (ex: 192.168.1.50)')
    parser.add_argument('--mount', default='live/stream', help='mountpoint no servidor RTSP (default live/stream)')
    parser.add_argument('--width', type=int, default=640)
    parser.add_argument('--height', type=int, default=360)
    parser.add_argument('--fps', type=int, default=15)
    args = parser.parse_args()

    cmd = build_ffmpeg_cmd(args.pi_ip, args.mount, args.width, args.height, args.fps)
    print("Executando ffmpeg:")
    print(cmd)
    # usa shell=True porque o comando contém formatos diferentes por SO; cuidado com injeção em uso real
    proc = subprocess.Popen(cmd, shell=True)
    try:
        proc.wait()
    except KeyboardInterrupt:
        print("Interrompendo stream (Ctrl+C)...")
        proc.terminate()

if __name__ == "__main__":
    main()
