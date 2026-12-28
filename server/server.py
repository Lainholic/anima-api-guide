#!/usr/bin/env python3
"""anima API 서버 (표준 라이브러리만 사용).

sd-cli 실행 파일과 모델 파일이 준비된 환경에서 실행합니다.

환경변수:
    ANIMA_TOKEN        Bearer 토큰 (필수)
    ANIMA_SD_CLI       sd-cli 실행 파일 경로 (기본: ./run-sd-cli)
    ANIMA_MODEL_DIR    모델 파일 폴더 (기본: ./models)
    ANIMA_PORT         포트 (기본: 8765)

엔드포인트:
    GET  /health
    POST /generate          -> {"request_id": ...}
    GET  /status/{id}       -> {"status": "running"|"completed", ...}
    GET  /images/{id}.png   -> PNG
"""
import json
import os
import subprocess
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOKEN = os.environ["ANIMA_TOKEN"]
SD_CLI = os.environ.get("ANIMA_SD_CLI", "./run-sd-cli")
MODEL_DIR = Path(os.environ.get("ANIMA_MODEL_DIR", "./models"))
PORT = int(os.environ.get("ANIMA_PORT", "8765"))
OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

jobs = {}
lock = threading.Lock()


def run_generation(job_id, prompt, width, height, steps, seed):
    out = OUTPUT_DIR / f"{job_id}.png"
    cmd = [
        SD_CLI,
        "--diffusion-model", str(MODEL_DIR / "anima-q4.gguf"),
        "--llm", str(MODEL_DIR / "qwen3-q4.gguf"),
        "--vae", str(MODEL_DIR / "vae.safetensors"),
        "-p", prompt,
        "-W", str(width),
        "-H", str(height),
        "--steps", str(steps),
        "-s", str(seed),
        "-o", str(out),
    ]
    started = time.time()
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        with lock:
            jobs[job_id].update(
                status="completed",
                elapsed_seconds=round(time.time() - started, 3),
                image_url=f"/images/{job_id}.png",
                image_bytes=out.stat().st_size,
            )
    except Exception as e:  # noqa: BLE001
        with lock:
            jobs[job_id].update(status="failed", error=str(e))


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        return self.headers.get("Authorization") == "Bearer " + TOKEN

    def do_GET(self):
        if self.path == "/health":
            return self._send_json(200, {"ok": True, "service": "anima-cpu",
                                         "queue": "single-flight",
                                         "mode": "async"})
        if not self._authorized():
            return self._send_json(401, {"ok": False, "error": "unauthorized"})
        if self.path.startswith("/status/"):
            job_id = self.path.split("/", 2)[2]
            with lock:
                job = jobs.get(job_id)
            if not job:
                return self._send_json(404, {"ok": False, "error": "not found"})
            return self._send_json(200, {"ok": True, "request_id": job_id, **job})
        if self.path.startswith("/images/"):
            name = Path(self.path).name
            file = OUTPUT_DIR / name
            if not file.exists():
                return self._send_json(404, {"ok": False, "error": "not found"})
            data = file.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return self._send_json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self._authorized():
            return self._send_json(401, {"ok": False, "error": "unauthorized"})
        if self.path != "/generate":
            return self._send_json(404, {"ok": False, "error": "not found"})
        length = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(length) or b"{}")
        width = int(data.get("width", 512))
        height = int(data.get("height", 512))
        steps = int(data.get("steps", 4))
        if width != 512 or height != 512:
            return self._send_json(400, {"ok": False,
                                         "error": "only 512x512 is allowed"})
        if not 1 <= steps <= 4:
            return self._send_json(400, {"ok": False,
                                         "error": "steps must be 1-4"})
        job_id = uuid.uuid4().hex
        with lock:
            jobs[job_id] = {"status": "running", "width": width,
                            "height": height, "steps": steps}
        threading.Thread(
            target=run_generation,
            args=(job_id, data.get("prompt", ""), width, height, steps,
                  int(data.get("seed", 42))),
            daemon=True,
        ).start()
        return self._send_json(200, {"ok": True, "request_id": job_id,
                                     "status": "queued",
                                     "status_url": f"/status/{job_id}"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
