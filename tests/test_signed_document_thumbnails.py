import unittest

from src.signed_document_thumbnails import MatterIntake, ThumbnailDelivery, deliver_thumbnail


class RecordingClient:
    def __init__(self) -> None:
        self.calls = []

    def upload_image(self, document: bytes, filename: str) -> str:
        self.calls.append(("upload", filename, document))
        return "uploaded-signed-document"

    def resize(self, image: str, width: int, height: int) -> str:
        self.calls.append(("resize", image, width, height))
        return "thumbnail-640x480"


class ThumbnailDecisionTest(unittest.TestCase):
    def test_deadline_within_three_days_is_priority_delivery(self) -> None:
        client = RecordingClient()
        matter = MatterIntake("matter-1042", "signed-intake.pdf", b"pdf", 3)

        result = deliver_thumbnail(matter, client)

        self.assertEqual(result, ThumbnailDelivery("matter-1042", "thumbnail-640x480", "priority"))
        self.assertEqual(client.calls[1], ("resize", "uploaded-signed-document", 640, 480))


if __name__ == "__main__":
    unittest.main()
