from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image, UnidentifiedImageError


@dataclass
class CompressionResult:
    image_bytes: bytes
    mime_type: str
    width: int
    height: int
    output_size: int
    original_size: int
    ratio: float


def _resize_for_speed(image: Image.Image, max_side: int) -> Image.Image:
    width, height = image.size
    longest_side = max(width, height)
    if longest_side <= max_side:
        return image

    scale = max_side / longest_side
    new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return image.resize(new_size, Image.Resampling.LANCZOS)


def _squared_distances_chunked(X: np.ndarray, centroids: np.ndarray, chunk_size: int) -> np.ndarray:
    labels = np.empty(X.shape[0], dtype=np.int32)

    for start in range(0, X.shape[0], chunk_size):
        stop = min(start + chunk_size, X.shape[0])
        chunk = X[start:stop]
        distances = np.sum((chunk[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
        labels[start:stop] = np.argmin(distances, axis=1)

    return labels


def _run_kmeans(X: np.ndarray, K: int, max_iters: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    sample_size = min(X.shape[0], max(2000, K * 300))
    sample_indices = rng.choice(X.shape[0], size=sample_size, replace=False)
    sample = X[sample_indices]

    init_indices = rng.choice(sample.shape[0], size=K, replace=False)
    centroids = sample[init_indices].astype(np.float32)

    for _ in range(max_iters):
        labels = _squared_distances_chunked(sample, centroids, chunk_size=4096)
        next_centroids = centroids.copy()

        for k in range(K):
            points = sample[labels == k]
            if len(points) == 0:
                next_centroids[k] = sample[rng.integers(0, sample.shape[0])]
            else:
                next_centroids[k] = np.mean(points, axis=0)

        if np.allclose(centroids, next_centroids, atol=0.5):
            centroids = next_centroids
            break

        centroids = next_centroids

    full_labels = _squared_distances_chunked(X, centroids, chunk_size=8192)
    return np.clip(np.rint(centroids), 0, 255).astype(np.uint8), full_labels


def _save_palette_png(labels: np.ndarray, centroids: np.ndarray, size: tuple[int, int]) -> bytes:
    width, height = size
    label_img = Image.fromarray(labels.reshape(height, width).astype(np.uint8), mode="P")

    palette = centroids[:, :3].flatten().tolist()
    palette.extend([0] * (768 - len(palette)))
    label_img.putpalette(palette)

    output = BytesIO()
    label_img.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _save_webp(rgb_pixels: np.ndarray, size: tuple[int, int], quality: int) -> bytes:
    width, height = size
    image = Image.fromarray(rgb_pixels.reshape(height, width, 3).astype(np.uint8), mode="RGB")
    output = BytesIO()
    image.save(output, format="WEBP", quality=quality, method=6)
    return output.getvalue()


def compress_image(
    input_bytes: bytes,
    *,
    K: int = 16,
    max_iters: int = 10,
    max_side: int = 512,
    output_format: str = "png",
) -> CompressionResult:
    if K < 2 or K > 256:
        raise ValueError("K must be between 2 and 256.")

    if max_iters < 1 or max_iters > 50:
        raise ValueError("max_iters must be between 1 and 50.")

    if max_side < 64 or max_side > 1600:
        raise ValueError("max_side must be between 64 and 1600.")

    try:
        image = Image.open(BytesIO(input_bytes))
        image.load()
    except UnidentifiedImageError as exc:
        raise ValueError("Uploaded file is not a valid image.") from exc

    image = _resize_for_speed(image, max_side)
    image = image.convert("RGBA") if "A" in image.getbands() else image.convert("RGB")
    width, height = image.size

    array = np.asarray(image)
    rgb = array[:, :, :3]
    X = rgb.reshape(-1, 3).astype(np.float32)

    centroids, labels = _run_kmeans(X, K=K, max_iters=max_iters)
    recovered_rgb = centroids[labels]

    output_format = output_format.lower()
    if output_format == "webp":
        output_bytes = _save_webp(recovered_rgb, (width, height), quality=82)
        mime_type = "image/webp"
    elif output_format == "png":
        if image.mode == "RGB":
            output_bytes = _save_palette_png(labels, centroids, (width, height))
        else:
            rgba = np.dstack((recovered_rgb.reshape(height, width, 3), array[:, :, 3]))
            output = BytesIO()
            Image.fromarray(rgba.astype(np.uint8), mode="RGBA").save(output, format="PNG", optimize=True)
            output_bytes = output.getvalue()
        mime_type = "image/png"
    else:
        raise ValueError("output_format must be png or webp.")

    output_size = len(output_bytes)
    original_size = len(input_bytes)
    ratio = original_size / output_size if output_size else 0

    return CompressionResult(
        image_bytes=output_bytes,
        mime_type=mime_type,
        width=width,
        height=height,
        output_size=output_size,
        original_size=original_size,
        ratio=ratio,
    )
