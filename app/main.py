"""Antarmuka Web (HTTP Server + REST API) dan CLI untuk Sistem Pakar Laptop.

Menjalankan web server secara default pada http://127.0.0.1:8000.
Dapat pula dijalankan dalam mode terminal interaktif menggunakan argumen `--cli`.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from engine.inference_engine import (
    ExpertSystemEngine,
    InputValidationError,
    KnowledgeBaseError,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_KB_PATH = BASE_DIR / "knowledge_base" / "rules.json"
STATIC_DIR = Path(__file__).resolve().parent / "static"


class ExpertSystemHTTPHandler(BaseHTTPRequestHandler):
    """HTTP handler untuk menyajikan UI web statis dan endpoint REST API."""

    engine: ExpertSystemEngine
    static_dir: Path = STATIC_DIR

    def log_message(self, format: str, *args: Any) -> None:
        """Menampilkan log ringkas permintaan HTTP di konsol."""
        print(f"[HTTP] {self.address_string()} - {format % args}")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_static_file(self, relative_path: str) -> None:
        clean_rel = relative_path.lstrip("/") or "index.html"
        target_path = (self.static_dir / clean_rel).resolve()

        # Cegah path traversal di luar direktori static.
        if not str(target_path).startswith(str(self.static_dir.resolve())):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Akses berkas ditolak."})
            return

        if not target_path.exists() or not target_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Halaman atau aset tidak ditemukan."})
            return

        content_type, _ = mimetypes.guess_type(str(target_path))
        if target_path.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif target_path.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        elif target_path.suffix == ".html":
            content_type = "text/html; charset=utf-8"
        else:
            content_type = content_type or "application/octet-stream"

        data = target_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        if path == "/api/knowledge-base":
            self._send_json(HTTPStatus.OK, self.engine.get_public_knowledge_base())
            return

        if path == "/":
            self._serve_static_file("index.html")
            return

        if path.startswith("/static/"):
            self._serve_static_file(path.removeprefix("/static/"))
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Endpoint '{path}' tidak ditemukan."})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/recommend":
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": f"Endpoint POST '{parsed.path}' tidak ditemukan."},
            )
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Body permintaan JSON tidak boleh kosong."},
            )
            return

        try:
            raw_body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(raw_body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Format JSON pada body permintaan tidak valid."},
            )
            return

        if not isinstance(payload, dict) or "facts" not in payload:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Payload JSON harus memiliki kunci 'facts' berupa objek {kode: cf}."},
            )
            return

        try:
            result = self.engine.infer(payload["facts"])
        except InputValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, result)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    kb_path: Path = DEFAULT_KB_PATH,
) -> ThreadingHTTPServer:
    """Membuat instance HTTP server dengan mesin inferensi terpasang."""
    engine = ExpertSystemEngine(kb_path)

    class ConfiguredHandler(ExpertSystemHTTPHandler):
        pass

    ConfiguredHandler.engine = engine
    return ThreadingHTTPServer((host, port), ConfiguredHandler)


def run_cli(kb_path: Path = DEFAULT_KB_PATH) -> None:
    """Mode interaktif CLI sebagai alternatif demonstrasi di terminal."""
    engine = ExpertSystemEngine(kb_path)
    kb = engine.get_public_knowledge_base()

    print("=" * 68)
    print("  SISTEM PAKAR REKOMENDASI PEMILIHAN LAPTOP (FORWARD CHAINING + CF)")
    print("=" * 68)
    print("Pilih kode kriteria (pisahkan dengan koma, contoh: G02,G06,G11,G16)")
    print("Atau ketik 'keluar' untuk berhenti.\n")

    for fact in kb["facts"]:
        print(f"  [{fact['code']}] ({fact['category']:10}) - {fact['name']}")

    while True:
        raw_codes = input("\nMasukkan kode fakta: ").strip()
        if raw_codes.lower() in {"keluar", "exit", "q"}:
            print("Terima kasih telah menggunakan sistem pakar.")
            break

        if not raw_codes:
            print("[Peringatan] Input kosong. Silakan masukkan minimal satu kode fakta.")
            continue

        codes = [item.strip().upper() for item in raw_codes.split(",") if item.strip()]
        selected: dict[str, float] = {}
        invalid_cf = False

        for code in codes:
            if code not in engine.facts:
                selected[code] = 1.0
                continue
            raw_cf = input(
                f"  Tingkat keyakinan untuk {code} ({engine.facts[code]['name']}) "
                "[0.4 / 0.6 / 0.8 / 1.0, default=1.0]: "
            ).strip()
            if not raw_cf:
                selected[code] = 1.0
            else:
                try:
                    selected[code] = float(raw_cf)
                except ValueError:
                    print(f"[Error] Nilai keyakinan '{raw_cf}' bukan angka yang valid.")
                    invalid_cf = True
                    break

        if invalid_cf:
            continue

        try:
            result = engine.infer(selected)
        except InputValidationError as exc:
            print(f"[Validasi Gagal] {exc}")
            continue

        print("\n" + "-" * 68)
        print(f"Status : {result['status']}")
        print(f"Ringkasan: {result['message']}")
        print(f"Iterasi Forward Chaining: {result['iterations']}")

        if result["derived_profiles"]:
            print("\nProfil Antara yang Terbentuk:")
            for prof in result["derived_profiles"]:
                print(f"  - {prof['code']} ({prof['name']}): CF = {prof['cf']} ({prof['percentage']}%)")

        if result["recommendations"]:
            print("\nPeringkat Rekomendasi Laptop:")
            for idx, rec in enumerate(result["recommendations"], start=1):
                print(
                    f"  {idx}. {rec['title']} [{rec['code']}] -> "
                    f"CF = {rec['cf']} ({rec['percentage']}%) [{rec['confidence_label']}]"
                )
                print(f"     Kisaran Harga : {rec['price_range']}")
                print(f"     Contoh Seri   : {', '.join(rec['examples'])}")

        print("\nAturan Aktif (Fired Rules):")
        for rule in result["fired_rules"]:
            cond_str = f" {rule['operator']} ".join(
                f"{c['code']}({c['cf']})" for c in rule["conditions"]
            )
            print(
                f"  - [{rule['rule_id']}] (Iter {rule['iteration']}) "
                f"IF {cond_str} THEN {rule['conclusion']} | "
                f"CF_premis={rule['cf_premise']} x CF_pakar={rule['cf_expert']} = {rule['cf_rule_result']}"
            )
        print("-" * 68)


def main() -> None:
    """Entry point utama aplikasi."""
    parser = argparse.ArgumentParser(
        description="Sistem Pakar Rekomendasi Pemilihan Laptop (Forward Chaining + CF)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host web server (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port web server (default: 8000)")
    parser.add_argument("--cli", action="store_true", help="Jalankan dalam mode CLI interaktif")
    args = parser.parse_args()

    try:
        if args.cli:
            run_cli()
            return

        server = create_server(host=args.host, port=args.port)
    except KnowledgeBaseError as exc:
        print(f"[Fatal] Gagal memuat basis pengetahuan: {exc}")
        raise SystemExit(1) from exc
    except OSError as exc:
        print(f"[Fatal] Gagal membuka server pada {args.host}:{args.port}: {exc}")
        raise SystemExit(1) from exc

    url = f"http://{args.host}:{args.port}"
    print(f"Sistem Pakar Rekomendasi Laptop berjalan di {url}")
    print("Tekan Ctrl+C untuk menghentikan server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
