"""Generate or validate the committed OpenAPI schema."""

import argparse
import json
from pathlib import Path
from typing import cast

from app.api.deps import Services
from app.api.server import new_api

DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parents[2] / "openapi.json"


def render_openapi_json() -> str:
    app = new_api(cast(Services, object()))
    schema = app.openapi()
    return json.dumps(schema, indent=2, sort_keys=True) + "\n"


def write_openapi(path: Path) -> None:
    path.write_text(render_openapi_json(), encoding="utf-8")


def check_openapi(path: Path) -> None:
    expected = render_openapi_json()
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if current != expected:
        raise RuntimeError(
            f"{path} is out of date. Run `make openapi` to regenerate the OpenAPI schema."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--check", action="store_true", help="fail if output is outdated")
    args = parser.parse_args()
    output = args.output.resolve()

    if args.check:
        check_openapi(output)
        return
    write_openapi(output)


if __name__ == "__main__":
    main()
