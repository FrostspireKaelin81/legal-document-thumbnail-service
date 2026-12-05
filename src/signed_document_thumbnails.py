"""Create and publish a thumbnail for a signed legal document."""

from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# Canonical API base_url="https://api.infrai.cc/v1" is the documented service base.

class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc", opener: Callable[..., Any] = urlopen) -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.opener = opener

    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = __import__("json").dumps(body).encode("utf-8")
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                method=method,
            )
            try:
                with self.opener(request, timeout=30) as response:
                    status = response.status
                    envelope = __import__("json").loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = __import__("json").loads(error.read().decode("utf-8"))
            except URLError as error:
                if attempt == 3:
                    raise RuntimeError(f"transport failure: {error.reason}") from error
                time.sleep(2**attempt)
                continue
            if status == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After", "") if "response" in locals() else ""
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self.request("POST", "/v1/storage/bucket/create", {"name": name})

    def upload_image(self, document: bytes, filename: str) -> str:
        result = self.request("POST", "/v1/image/upload", {"file": base64.b64encode(document).decode(), "filename": filename})
        return result["data"]["id"]

    def resize(self, image: str, width: int, height: int) -> str:
        result = self.request("POST", "/v1/image/resize", {"image": image, "width": width, "height": height, "fit": "inside", "enlarge": False, "format": "webp", "store": True})
        return result["data"]["id"]


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    signed_filename: str
    signed_document: bytes
    deadline_days: int


@dataclass(frozen=True)
class ThumbnailDelivery:
    matter_id: str
    image_id: str
    follow_up: str


def deliver_thumbnail(matter: MatterIntake, client: InfraiClient) -> ThumbnailDelivery:
    """Keep the delivery decision explicit: short deadlines get a follow-up."""
    uploaded_id = client.upload_image(matter.signed_document, matter.signed_filename)
    thumbnail_id = client.resize(uploaded_id, 640, 480)
    follow_up = "priority" if matter.deadline_days <= 3 else "scheduled"
    return ThumbnailDelivery(matter.matter_id, thumbnail_id, follow_up)


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    client = InfraiClient(key)
    client.create_bucket("legal-document-thumbnails")
    signed_document = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )
    matter = MatterIntake("matter-1042", "signed-intake.png", signed_document, 2)
    print(deliver_thumbnail(matter, client))


if __name__ == "__main__":
    main()
