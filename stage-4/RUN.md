# Run

From this folder:

```sh
docker build -t dossier . && docker run --rm -p 8080:8080 -e PORT=8080 \
  -e NIMBLE_API_KEY="$NIMBLE_API_KEY" dossier
```

`GET http://localhost:8080/health` answers `{"status": "ok"}` once it is up. Open
`http://localhost:8080/` in a browser and sign up to use the screens.

Without Docker (Python 3.12): `pip install -r requirements.txt`, then `python -m app`
with the variables below in the environment. State then goes to `./data`.

| Variable | Meaning |
|---|---|
| `PORT` | Listening port, default 8080 |
| `DATA_DIR` | Where state is kept; the image uses `/srv/data`, on the container's filesystem. It survives a restart of the same container (add a volume to outlive the container) |
| `NIMBLE_API_KEY` | Nimble credential (required for research) |
| `NIMBLE_BASE_URL` | Nimble endpoint. Leave unset for the live API; never pass it empty |
| `TAVILY_API_KEY`, `TAVILY_BASE_URL` | Optional second provider |
| `KERNEL_API_KEY`, `KERNEL_BASE_URL`, `BROWSERBASE_API_KEY`, `BROWSERBASE_BASE_URL` | Optional browser vendors |

## Against the local mock

See `challenges/dossier/web/README.md` in the kickoff checkout. With the mock container
named `web` on a Docker network, add `--network <network>` and set
`NIMBLE_API_KEY=local NIMBLE_BASE_URL=http://web:8080/nimble TAVILY_API_KEY=local
TAVILY_BASE_URL=http://web:8080/tavily` with `-e`. The browser vendors, if used, take
any key and `http://web:8080/kernel` or `http://web:8080/browserbase`.
