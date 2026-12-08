# Row Gate

Row Gate validates a single specification row through a Python HTTP API. The browser lets you try raw JSON, filter accepted rows, and inspect one result at a time.

All data in this repository is fictional and provided for learning.

## Run locally

From the repository root, with Docker and Docker Compose installed:

```sh
docker compose up --build
```

Open [localhost:8000](http://localhost:8000). The page and API share one server. Press Ctrl+C to stop the demo.

To run without Docker, use Python 3.12 or newer:

```sh
python -m row_gate.server
```

## Try an accepted and a rejected row

Click **Validate row** with the prefilled example. The API trims the description, returns the accepted row, and adds it to the list. Then click **Load invalid example** and **Validate row**. The API reports four field errors, and the accepted list keeps the same entries.

Use the filter and select a visible row to inspect its JSON. The browser stores your filter and selection across reloads. Accepted submissions stay in the current tab's session. Submitting the same SKU updates its entry for that session.

You can also call the API directly:

```sh
curl -i http://localhost:8000/api/rows \
  -H 'Content-Type: application/json' \
  -d '{"sku":"NB-0805","description":"  Spiral notebook  ","quantity":8,"unit":"pcs"}'
```

Change `"quantity":8` to `"quantity":"8"` and run the command again. The API returns HTTP 422 with an error for `quantity`.

## API contract

`POST /api/rows` accepts one JSON object. These four fields are required. Extra fields are rejected so a misspelled field surfaces as an input error.

| Field | Accepted input |
| --- | --- |
| `sku` | Two uppercase ASCII letters, a hyphen, and four digits, e.g. `AB-0123` |
| `description` | A string containing 1–80 characters after surrounding whitespace is trimmed |
| `quantity` | A JSON integer from 1 to 10,000. Strings, decimals, and booleans are rejected. |
| `unit` | One of `pcs`, `m`, or `kg` |

| HTTP status | Response |
| --- | --- |
| 200 | `{"row": {...}}` with the validated and normalized row |
| 400 | Missing body or invalid UTF-8 JSON, including duplicate keys and non-JSON values such as `NaN` |
| 413 | Request body exceeds 8,192 bytes |
| 415 | Request media type is different from `application/json` |
| 422 | Valid JSON that fails the row rules |

Errors include `error.code` and `error.message`. A 422 response also includes `error.fields`, which maps each rejected field to a readable explanation. `GET /api/examples` returns the fictional rows used when the page loads.

## Why validate in the API?

Any client can send a request directly and bypass browser checks. The API therefore applies one set of rules to every submission and returns the canonical row only after validation succeeds. The page renders those returned values and displays errors from the same API.

## Run the tests

```sh
python -m unittest discover -s tests -v
```

The tests start a local server on an ephemeral port and exercise HTTP requests, successful normalization, and input rejection. The project uses only the Python standard library.
