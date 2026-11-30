"""Process entry point: serve the application on 0.0.0.0:$PORT."""

import os

import uvicorn

from app.application import create_app


def main() -> None:
    uvicorn.run(
        create_app(),
        host="0.0.0.0",
        port=int(os.environ.get("PORT") or 8080),
        access_log=False,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
