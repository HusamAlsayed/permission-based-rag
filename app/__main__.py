import uvicorn

from app.config import load_config


def main() -> None:
    config = load_config()
    server = config.server
    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host=server.host,
        port=server.port,
        log_level=server.log_level,
        # Telemetry has its own access log, which also names the user.
        access_log=not config.telemetry.enabled,
    )


if __name__ == "__main__":
    main()
