"""Loopback-only HTTP bridge for the CellVibe browser workbench.

Runs on the researcher's own machine. Uploaded bytes are written to a temporary
file, analysed by the existing CellVibe Python package, and deleted.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import platform
import traceback
import tempfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from cellvibe import __version__
from cellvibe.analysis import SignalValidationError
from cellvibe.cli import build_report
from cellvibe.modalities.acoustic import ModalityValidationError
from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text

DEFAULT_ALLOWED_ORIGINS = (
    "https://cellvibe-workbench.vercel.app",
    "https://pcj-portfolio.vercel.app",
)
DEFAULT_MAX_UPLOAD_BYTES = 512 * 1024 * 1024


def analyse_file(
    path: str | Path,
    *,
    mode: str,
    include_spectrum: bool = False,
) -> dict[str, Any]:
    """Run an existing CellVibe Python analysis on a temporary local file."""
    source = Path(path)
    if not source.is_file():
        raise ValueError("The temporary input file is unavailable.")

    if mode == "csv":
        report = build_report(source)
        report["tool"] = "cellvibe-python-workbench"
        report["input"]["size_bytes"] = source.stat().st_size
        report["execution"] = {
            "engine": "CellVibe Python package",
            "python_version": platform.python_version(),
            "processing_location": "researcher_local_machine",
            "raw_input_modified": False,
            "temporary_upload_deleted_after_response": True,
        }
        report["generated_at"] = datetime.now(timezone.utc).isoformat()
        return report

    if mode != "nanotracker":
        raise ValueError("Unsupported analysis mode. Choose 'csv' or 'nanotracker'.")

    summary = read_jpk_nanotracker_text(source)
    summary_report = summary.to_dict()
    report: dict[str, Any] = {
        "report_schema_version": "1.0",
        "tool": "cellvibe-python-workbench",
        "tool_version": __version__,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "execution": {
            "engine": "CellVibe Python JPK NanoTracker parser",
            "python_version": platform.python_version(),
            "processing_location": "researcher_local_machine",
            "raw_input_modified": False,
            "temporary_upload_deleted_after_response": True,
        },
        "input": {
            "filename": summary.source_filename,
            "size_bytes": summary.source_size_bytes,
            "sha256": summary.source_sha256,
            "sample_count": summary.actual_point_count,
        },
        "analysis_type": "jpk_nanotracker_text_export_quality_control",
        "summary": summary_report,
        "spectrum": {
            "status": "not_requested",
            "note": "The single-recording SciPy spectrum is an optional separate analysis.",
        },
        "scope": summary_report["scope"],
    }

    if include_spectrum:
        try:
            from cellvibe.modalities.nanotracker_spectrum import (
                compute_x_force_periodogram,
            )
            from cellvibe.modalities.nanotracker_spectrum_cli import (
                read_time_and_xforce,
            )

            times, x_force = read_time_and_xforce(source)
            periodogram = compute_x_force_periodogram(times, x_force)
            report["spectrum"] = {
                "status": "computed",
                "channel": "xSignal1",
                "unit": summary.units[summary.columns.index("xSignal1")],
                "periodogram": periodogram,
            }
        except (ImportError, ModalityValidationError, ValueError) as exc:
            report["spectrum"] = {
                "status": "not_computed",
                "reason": str(exc),
                "note": (
                    "NanoTracker file-level QC succeeded, but the optional "
                    "single-recording spectrum could not be calculated."
                ),
            }

    return report


class _WorkbenchServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address: tuple[str, int],
        handler: type[BaseHTTPRequestHandler],
        *,
        allowed_origins: set[str],
        max_upload_bytes: int,
    ) -> None:
        super().__init__(address, handler)
        self.allowed_origins = allowed_origins
        self.max_upload_bytes = max_upload_bytes


class WorkbenchRequestHandler(BaseHTTPRequestHandler):
    server: _WorkbenchServer
    server_version = "CellVibeLocalBridge/0.1"

    def log_message(self, format_string: str, *args: object) -> None:
        print("CellVibe bridge: " + format_string % args)

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        return origin is None or origin in self.server.allowed_origins

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_cors_headers(self) -> None:
        origin = self.headers.get("Origin")
        if origin and origin in self.server.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header(
                "Access-Control-Allow-Headers",
                "Content-Type, X-CellVibe-Filename",
            )
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self) -> None:
        if not self._origin_allowed():
            self._send_json(403, {"error": "This website origin is not allowed."})
            return
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        if not self._origin_allowed():
            self._send_json(403, {"error": "This website origin is not allowed."})
            return
        if urlparse(self.path).path != "/health":
            self._send_json(404, {"error": "Route not found."})
            return
        self._send_json(
            200,
            {
                "ok": True,
                "service": "cellvibe-local-python-bridge",
                "version": "0.1.0",
                "cellvibe_package_version": __version__,
                "python_version": platform.python_version(),
                "features": [
                    "csv_descriptive_qc",
                    "jpk_nanotracker_streaming_qc",
                    "jpk_nanotracker_scipy_periodogram",
                ],
                "processing_location": "this_computer",
            },
        )

    def do_POST(self) -> None:
        if not self._origin_allowed():
            self._send_json(403, {"error": "This website origin is not allowed."})
            return

        parsed = urlparse(self.path)
        if parsed.path != "/api/analyze":
            self._send_json(404, {"error": "Route not found."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._send_json(411, {"error": "A valid Content-Length header is required."})
            return
        if content_length <= 0:
            self._send_json(400, {"error": "The uploaded file is empty."})
            return
        if content_length > self.server.max_upload_bytes:
            self._send_json(
                413,
                {
                    "error": (
                        "File is larger than the local bridge limit of "
                        f"{self.server.max_upload_bytes // (1024 * 1024)} MB."
                    )
                },
            )
            return

        params = parse_qs(parsed.query)
        mode = params.get("mode", [""])[0]
        include_spectrum = params.get("spectrum", ["0"])[0] == "1"
        original_name = unquote(self.headers.get("X-CellVibe-Filename", "recording"))
        original_name = original_name.replace("\\", "/").split("/")[-1].strip()
        if not original_name or original_name in {".", ".."}:
            original_name = "recording"
        suffix = Path(original_name).suffix.lower()
        if mode == "csv" and suffix != ".csv":
            self._send_json(400, {"error": "CSV mode requires a .csv file."})
            return
        if mode == "nanotracker" and suffix not in {".txt", ".dat"}:
            self._send_json(
                400,
                {"error": "NanoTracker mode requires a JPK TEXT EXPORT .txt or .dat file."},
            )
            return

        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="cellvibe-", suffix=suffix or ".tmp", delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)
                remaining = content_length
                while remaining:
                    chunk = self.rfile.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise ValueError("The file upload ended before all bytes arrived.")
                    temp_file.write(chunk)
                    remaining -= len(chunk)

            report = analyse_file(
                temp_path,
                mode=mode,
                include_spectrum=include_spectrum,
            )
            if "input" in report:
                report["input"]["filename"] = original_name
            if "summary" in report and isinstance(report["summary"], dict):
                source = report["summary"].get("source")
                if isinstance(source, dict):
                    source["filename"] = original_name
            self._send_json(200, report)
        except (SignalValidationError, ModalityValidationError, ValueError) as exc:
            self._send_json(422, {"error": str(exc)})
        except OSError as exc:
            self._send_json(500, {"error": f"Local file processing failed: {exc}"})
        except Exception:
            traceback.print_exc()
            self._send_json(
                500,
                {
                    "error": (
                        "Unexpected local analysis error. Check the bridge terminal "
                        "for the diagnostic, then retry with the original file."
                    )
                },
            )
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run a loopback-only Python service for the CellVibe browser workbench. "
            "Files are processed on this computer and temporary copies are deleted."
        )
    )
    parser.add_argument("--host", default="127.0.0.1", help="Loopback IP only (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--max-upload-mb",
        type=int,
        default=512,
        help="Maximum request size in MB (default: 512)",
    )
    parser.add_argument(
        "--allow-origin",
        action="append",
        dest="allowed_origins",
        help="Allowed website origin; when supplied, replaces the built-in origins.",
    )
    args = parser.parse_args()

    try:
        if not ipaddress.ip_address(args.host).is_loopback:
            parser.error("--host must be a loopback address such as 127.0.0.1")
        if not 1 <= args.port <= 65535:
            parser.error("--port must be between 1 and 65535")
        if args.max_upload_mb < 1:
            parser.error("--max-upload-mb must be at least 1")
    except ValueError:
        parser.error("--host must be a valid loopback IP address")

    origins = set(args.allowed_origins or DEFAULT_ALLOWED_ORIGINS)
    server = _WorkbenchServer(
        (args.host, args.port),
        WorkbenchRequestHandler,
        allowed_origins=origins,
        max_upload_bytes=args.max_upload_mb * 1024 * 1024,
    )
    print(f"CellVibe Python bridge listening at http://{args.host}:{args.port}")
    print(f"Allowed browser origins: {', '.join(sorted(origins))}")
    print(f"Maximum file size: {args.max_upload_mb} MB")
    print("Press Ctrl+C to stop. Files are processed locally and temporary uploads are deleted.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping CellVibe Python bridge.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
