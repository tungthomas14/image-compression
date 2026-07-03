from __future__ import annotations

import base64
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from compressor import compress_image


ROOT_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT_DIR / "frontend"
MAX_UPLOAD_BYTES = 12 * 1024 * 1024


def _parse_multipart(body: bytes, content_type: str) -> dict[str, object]:
    boundary_marker = "boundary="
    if boundary_marker not in content_type:
        raise ValueError("Missing multipart boundary.")

    boundary = content_type.split(boundary_marker, 1)[1].strip().strip('"').encode()
    fields: dict[str, object] = {}

    for raw_part in body.split(b"--" + boundary):
        part = raw_part.strip(b"\r\n")
        if not part or part == b"--":
            continue

        header_blob, _, content = part.partition(b"\r\n\r\n")
        if not header_blob:
            continue

        headers = header_blob.decode("utf-8", errors="replace").split("\r\n")
        disposition = next((line for line in headers if line.lower().startswith("content-disposition:")), "")

        name = None
        filename = None
        for piece in disposition.split(";"):
            piece = piece.strip()
            if piece.startswith("name="):
                name = piece.split("=", 1)[1].strip('"')
            elif piece.startswith("filename="):
                filename = piece.split("=", 1)[1].strip('"')

        if not name:
            continue

        if filename is not None:
            fields[name] = {"filename": filename, "content": content}
        else:
            fields[name] = content.decode("utf-8", errors="replace")

    return fields


class AppHandler(BaseHTTPRequestHandler):
    server_version = "KMeansCompressor/0.1"

    def _send_json(self, payload: dict[str, object], status: int = 200) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_static(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return

        content = path.read_bytes()
        mime_type, _ = mimetypes.guess_type(path.name)
        self.send_response(200)
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def do_GET(self) -> None:
        route = unquote(self.path.split("?", 1)[0])
        if route == "/":
            self._send_static(FRONTEND_DIR / "index.html")
            return

        safe_route = route.lstrip("/")
        static_path = (FRONTEND_DIR / safe_route).resolve()
        if FRONTEND_DIR not in static_path.parents and static_path != FRONTEND_DIR:
            self.send_error(403)
            return

        self._send_static(static_path)

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/compress":
            self.send_error(404)
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self._send_json({"error": "Request body is empty."}, status=400)
            return

        if content_length > MAX_UPLOAD_BYTES:
            self._send_json({"error": "Image is too large. Please upload a file under 12 MB."}, status=413)
            return

        try:
            body = self.rfile.read(content_length)
            fields = _parse_multipart(body, self.headers.get("Content-Type", ""))
            file_field = fields.get("image")

            if not isinstance(file_field, dict):
                raise ValueError("Please upload an image.")

            K = int(fields.get("k", "16"))
            max_iters = int(fields.get("max_iters", "10"))
            max_side = int(fields.get("max_side", "512"))
            output_format = str(fields.get("output_format", "png"))

            result = compress_image(
                file_field["content"],
                K=K,
                max_iters=max_iters,
                max_side=max_side,
                output_format=output_format,
            )

            encoded_image = base64.b64encode(result.image_bytes).decode("ascii")
            self._send_json(
                {
                    "imageDataUrl": f"data:{result.mime_type};base64,{encoded_image}",
                    "mimeType": result.mime_type,
                    "width": result.width,
                    "height": result.height,
                    "originalSize": result.original_size,
                    "compressedSize": result.output_size,
                    "ratio": result.ratio,
                    "filename": f"kmeans-compressed.{output_format}",
                }
            )
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=400)
        except Exception as exc:
            self._send_json({"error": f"Compression failed: {exc}"}, status=500)


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"K-means image compressor running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
