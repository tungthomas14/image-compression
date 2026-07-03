# K-means Image Compressor

Small full-stack demo for compressing uploaded images with K-means algorithm.

## Live Demo

Try it here: https://image-compression-uw29.onrender.com

The demo runs on Render Free, so the first request can take a little while if the service is waking up.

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

## Notes

- `K` controls how many colors the compressed image keeps.
- PNG output uses a palette when possible, which matches the `centroids + idx` idea.
- Large images are resized before K-means so the demo stays responsive.
