# Dockerfile para Raspberry Pi 3B (ARM32v7)
FROM arm32v7/python:3.9-slim-buster

ENV DEBIAN_FRONTEND=noninteractive

# Instalar dependências do sistema (ffmpeg, libs para OpenCV runtime)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ffmpeg \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Instalar opencv-python-headless (mais leve) e outras libs Python
RUN pip install --no-cache-dir opencv-python-headless numpy

# Cria diretório da aplicação
WORKDIR /app
COPY app.py /app/
COPY haar/haarcascade_frontalface_default.xml /app/haar/haarcascade_frontalface_default.xml

# Porta exposta (rtsp server é externo, mas deixar para referência)
EXPOSE 8554

CMD ["python", "app.py"]
