from __future__ import annotations

from typing import Annotated

import uvicorn
from typer import Exit
from typer import Option, Typer
import typer

from money_cache.api.app import create_app
from money_cache.connectors.registry import build_connector_registry
from money_cache.infra.db import Database
from money_cache.infra.settings import get_settings
from money_cache.runner.client import RunnerClient
from money_cache.runner.android_control import AndroidCommandError, ScrcpyAdbBackend
from money_cache.runner.execution import ConnectorExecutionEngine
from money_cache.runner.service import PollingRunner

app = Typer(help="Money-cache control plane and local runner helpers.")


def build_android_backend(
    *,
    adb_serial: str | None,
    scrcpy_path: str,
    scrcpy_args_profile: list[str],
) -> ScrcpyAdbBackend:
    return ScrcpyAdbBackend(
        adb_serial=adb_serial,
        scrcpy_path=scrcpy_path,
        scrcpy_args_profile=scrcpy_args_profile,
    )


@app.command("serve")
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    uvicorn.run(create_app(get_settings()), host=host, port=port)


@app.command("init-db")
def init_db() -> None:
    settings = get_settings()
    db = Database(settings.database_url)
    db.create_all()


@app.command("run-once")
def run_once(
    base_url: Annotated[str, Option("--base-url")],
    admin_token: Annotated[str, Option("--admin-token")],
    device_name: Annotated[str, Option("--device-name")],
    device_kind: Annotated[str, Option("--device-kind")] = "android",
    adb_serial: Annotated[str | None, Option("--adb-serial")] = None,
    control_backend: Annotated[str, Option("--control-backend")] = "scrcpy_adb",
    scrcpy_path: Annotated[str, Option("--scrcpy-path")] = "scrcpy",
    scrcpy_args_profile: Annotated[list[str], Option("--scrcpy-arg")] = [],
    usb_debugging_ready: Annotated[bool, Option("--usb-debugging-ready/--usb-debugging-not-ready")] = True,
) -> None:
    android_backend = None
    if device_kind == "android" and control_backend == "scrcpy_adb":
        android_backend = build_android_backend(
            adb_serial=adb_serial,
            scrcpy_path=scrcpy_path,
            scrcpy_args_profile=scrcpy_args_profile,
        )
        try:
            android_backend.ensure_device()
        except AndroidCommandError as exc:
            typer.secho(str(exc), err=True, fg=typer.colors.RED)
            raise Exit(code=1) from exc

    client = RunnerClient(base_url=base_url, admin_token=admin_token)
    try:
        runner = PollingRunner(
            client=client,
            device_name=device_name,
            device_kind=device_kind,
            execution_engine=ConnectorExecutionEngine(
                build_connector_registry(),
                android_backend=android_backend,
            ),
            adb_serial=adb_serial,
            control_backend=control_backend,
            scrcpy_path=scrcpy_path,
            scrcpy_args_profile=scrcpy_args_profile,
            usb_debugging_ready=usb_debugging_ready,
        )
        runner.process_once()
    finally:
        client.close()
