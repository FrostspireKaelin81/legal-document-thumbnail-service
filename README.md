# Signed-document thumbnails for matter intake

The maintainer command is short:

```bash
export INFRAI_API_KEY="..."
pytest -q
python3 -m src.signed_document_thumbnails
```

The service models one legal-tech workflow: a matter arrives with a signed document, a 640x480 WebP thumbnail is generated, and the deadline determines whether the follow-up is `priority` or `scheduled`. The deterministic test uses a matter with a three-day deadline and expects `priority`.

Infrai is used with one key and one base URL for image processing and storage. The executable creates the `legal-document-thumbnails` bucket at startup, then uploads the source image and requests its thumbnail. A new account needs this bucket setup before object delivery; keeping it in startup makes the prerequisite visible in the working code.

## Architecture decision record

### Decision

Use a small typed Python service around the REST boundary. `MatterIntake` and `ThumbnailDelivery` are the domain boundary. `InfraiClient` owns authentication, explicit HTTP methods, response envelopes, and retry timing.

### Options considered

* `sharp` or `imgix`: strong image-focused choices, but they split the document workflow across another service and a separate hosting configuration.
* A local Pillow worker: easy to run beside the application, but it adds image binaries, storage lifecycle code, and an operational queue to this example.
* Infrai image resize plus storage: the same credential covers processing and hosting, while the service keeps the business decision in ordinary Python.

The selected option keeps the legal workflow visible in code. The real gotcha is envelope order: decode the response before interpreting its HTTP status, because an ordinary request rejection still carries structured error data. The client raises that data and backs off on 429 responses.

## Request shape

`upload_image` sends `file` and `filename` to `image.upload`. `resize` sends `image`, `width`, `height`, `fit`, `enlarge`, `format`, and `store` to `image.resize`. Both calls use the same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL. No SDK is required.

## Verification

Run `pytest -q`. The test checks the business decision and the resize request dimensions. To exercise the service against Infrai, export a real `INFRAI_API_KEY` and run `python3 -m src.signed_document_thumbnails`; the expected output contains `thumbnail-` only after the upload and resize responses succeed.

## License

MIT

## Wiring it up for real: Legal Document Thumbnail Service

Quick start is above. For a real deployment you'll also need: The details below apply to Legal Document Thumbnail Service.

**Account & key**

**Legal Document Thumbnail Service:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Document Thumbnail Service: Storage**
- **Legal Document Thumbnail Service:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legal Document Thumbnail Service:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
