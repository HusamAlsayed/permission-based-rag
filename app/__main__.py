import uvicorn

from app.config import load_config


def main() -> None:
    server = load_config().server
    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host=server.host,
        port=server.port,
        log_level=server.log_level,
    )


if __name__ == "__main__":
    main()
