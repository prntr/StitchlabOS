"""Render os_list.json for one release from os_list.template.json.

CI runs this on every tag (`.github/workflows/build-image.yml`, step
"Generate os_list.json"); `make test-image` renders the template with dummy
values through the same function, so a broken template fails locally first.
"""

import json
import os
import sys
from pathlib import Path

TEMPLATE = Path(__file__).parent / "os_list.template.json"

# Placeholder in the template -> environment variable CI sets.
PLACEHOLDERS = {
    "__IMAGE_URL__": "IMAGE_URL",
    "__EXTRACT_SIZE__": "EXTRACT_SIZE",
    "__EXTRACT_SHA256__": "EXTRACT_SHA256",
    "__IMAGE_DOWNLOAD_SIZE__": "IMAGE_DOWNLOAD_SIZE",
    "__IMAGE_DOWNLOAD_SHA256__": "IMAGE_DOWNLOAD_SHA256",
    "__RELEASE_DATE__": "RELEASE_DATE",
    "__TAG__": "RELEASE_TAG",
}


def render(template: str, values: dict[str, str]) -> str:
    """Substitute every placeholder and check what Imager needs to use the list."""
    text = template
    for placeholder, env in PLACEHOLDERS.items():
        assert placeholder in text, f"placeholder {placeholder} not in template"
        text = text.replace(placeholder, values[env])
    assert "__" not in text, "unsubstituted placeholder left in os_list.json"
    # Parse before writing: a malformed list makes Imager fail silently.
    data = json.loads(text)
    # Imager 2.x builds its "Select your Raspberry Pi device" step from
    # imager.devices alone. Without it the list is empty, Next stays disabled
    # and a fresh --repo user cannot get past the first step (beta6 and beta7
    # shipped that way).
    devices = data.get("imager", {}).get("devices", [])
    assert devices, "os_list.json has no imager.devices block"
    tags = {tag for device in devices for tag in device["tags"]}
    for entry in data["os_list"]:
        missing = set(entry["devices"]) - tags
        assert not missing, f"imager.devices lacks tags {sorted(missing)}"
    return text


def main() -> None:
    out = Path(sys.argv[1])
    text = render(TEMPLATE.read_text(), {env: os.environ[env] for env in PLACEHOLDERS.values()})
    out.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
