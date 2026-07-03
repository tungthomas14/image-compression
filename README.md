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

Or install dependencies in a fresh environment:

```bash
pip install -r requirements.txt
python backend/server.py
```

## Deploy on Render

1. Push this repository to GitHub.
2. Open Render and create a new Web Service from the GitHub repository.
3. Use these settings:

```text
Runtime: Python
Build Command: pip install -r requirements.txt
Start Command: python backend/server.py
Plan: Free
```

You can also use the included `render.yaml` as a Render Blueprint.

## Notes

- `K` controls how many colors the compressed image keeps.
- PNG output uses a palette when possible, which matches the `centroids + idx` idea.
- Large images are resized before K-means so the demo stays responsive.
