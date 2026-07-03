# K-means Image Compressor

Small full-stack demo for compressing uploaded images with K-means color quantization.

## Run

Use the existing virtual environment:

```bash
model/.venv/bin/python backend/server.py
```

Open:

```text
http://127.0.0.1:8000
```

## Notes

- `K` controls how many colors the compressed image keeps.
- PNG output uses a palette when possible, which matches the `centroids + idx` idea.
- Large images are resized before K-means so the demo stays responsive.
