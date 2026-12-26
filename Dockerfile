FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 CINEMATIC_WORKSPACE=/var/lib/cinematic-studio BLENDER_PATH=/usr/bin/blender INKSCAPE_PATH=/usr/bin/inkscape FFMPEG_PATH=/usr/bin/ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends blender inkscape ffmpeg ca-certificates fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY cinematic_studio ./cinematic_studio
COPY schemas ./schemas
COPY web_api ./web_api
RUN python -m pip install --upgrade pip && python -m pip install . fastapi==0.115.12 uvicorn[standard]==0.34.2
RUN useradd --create-home --uid 10001 studio && mkdir -p /var/lib/cinematic-studio && chown -R studio:studio /var/lib/cinematic-studio
USER studio
EXPOSE 8080
CMD ["uvicorn", "web_api.app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
