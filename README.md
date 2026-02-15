# Video Segment Finder

Monorepo con backend FastAPI + worker RQ + frontend React servidos en **un solo puerto (8080)**.

## Requisitos
- Docker + Docker Compose
- Linux host
- ffmpeg se instala dentro de contenedores

## Arranque
```bash
docker compose -f infra/docker-compose.yml up --build
```

Abrir UI: http://localhost:8080

## API rápida
Subida multiarchivo:
```bash
curl -X POST http://localhost:8080/api/jobs \
  -F "prompt=red car" \
  -F "files=@/path/video1.mp4" \
  -F "files=@/path/video2.mp4"
```

Consultar estado:
```bash
curl http://localhost:8080/api/jobs/<job_id>
```

Resultados:
```bash
curl http://localhost:8080/api/jobs/<job_id>/results
```

## Detectores y SAM2
Variables principales:
- `DETECTOR=mock|groundingdino|yoloworld`
- `USE_SAM2=true|false`
- `SAM2_MODEL_PATH=/models/sam2/...`

Si faltan dependencias/pesos, la app mantiene fallback seguro (mock/MVP).

## Tests
```bash
PYTHONPATH=. pytest backend/tests -q
```
