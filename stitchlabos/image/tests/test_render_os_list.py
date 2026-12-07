"""os_list.json as CI renders it from os_list.template.json, with dummy values."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
# render_os_list.py runs as a script in CI; load it as a module.
spec = importlib.util.spec_from_file_location("render_os_list", HERE.parent / "render_os_list.py")
render_os_list = importlib.util.module_from_spec(spec)
sys.modules["render_os_list"] = render_os_list
spec.loader.exec_module(render_os_list)

VALUES = {
    "IMAGE_URL": "https://github.com/prntr/StitchlabOS/releases/download/v9.9.9/StitchLabOS-v9.9.9.img.xz",
    "EXTRACT_SIZE": "4579132416",
    "EXTRACT_SHA256": "a" * 64,
    "IMAGE_DOWNLOAD_SIZE": "972217660",
    "IMAGE_DOWNLOAD_SHA256": "b" * 64,
    "RELEASE_DATE": "2026-12-07",
    "RELEASE_TAG": "v9.9.9",
}


def rendered() -> dict:
    text = render_os_list.render(render_os_list.TEMPLATE.read_text(), VALUES)
    return json.loads(text)


def test_template_renders_to_one_stitchlabos_entry():
    data = rendered()
    [entry] = data["os_list"]
    assert entry["name"] == "StitchLabOS"
    assert entry["url"] == VALUES["IMAGE_URL"]
    assert entry["image_download_size"] == 972217660
    assert entry["init_format"] == "cloudinit-rpi"
    assert "/v9.9.9/" in entry["icon"]


def test_every_os_device_tag_has_an_imager_device():
    # Imager 2.x fills its device step from imager.devices only; beta6 and
    # beta7 shipped without it and showed an empty list.
    data = rendered()
    tags = {t for d in data["imager"]["devices"] for t in d["tags"]}
    for entry in data["os_list"]:
        assert set(entry["devices"]) <= tags
    names = {d["name"] for d in data["imager"]["devices"]}
    assert {"Raspberry Pi 4", "Raspberry Pi 5"} <= names


def test_a_list_without_imager_devices_is_refused():
    template = render_os_list.TEMPLATE.read_text().replace('"imager":', '"not_imager":')
    with pytest.raises(AssertionError, match="no imager.devices"):
        render_os_list.render(template, VALUES)


def test_an_os_device_without_imager_device_is_refused():
    template = render_os_list.TEMPLATE.read_text().replace('"pi4-64bit"]', '"pi3-64bit"]')
    with pytest.raises(AssertionError, match="lacks tags"):
        render_os_list.render(template, VALUES)
