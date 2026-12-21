"""Unit tests for the cross-platform 1-Tap Workspace Hub builder and wirer."""

import json
from pathlib import Path
import tempfile
import unittest
import uuid
import zipfile

from generator.apps import APPS
from generator.hub_builder import (
    WORKSPACE_APP_ORDER,
    build_hub_profile,
    discover_installed_profiles,
    match_workspace_profiles,
    wire_hub_return_keys,
)
from generator.profile_builder import DEVICES, OS_TARGETS


def _make_fake_sdprofile(profiles_dir: Path, name: str, model: str, page_count: int = 2, actions_p1: dict = None) -> str:
    prof_uuid = str(uuid.uuid4()).upper()
    prof_dir = profiles_dir / f"{prof_uuid}.sdProfile"
    page_uuids = [str(uuid.uuid4()) for _ in range(page_count)]
    default_uuid = str(uuid.uuid4())

    prof_dir.mkdir(parents=True)
    root = {
        "Device": {"Model": model, "UUID": "@(1)[4057/108/TEST]"},
        "Name": name,
        "Pages": {
            "Current": page_uuids[0],
            "Default": default_uuid,
            "Pages": page_uuids,
        },
        "Version": "3.0",
    }
    (prof_dir / "manifest.json").write_text(json.dumps(root), encoding="utf-8")

    for i, pu in enumerate(page_uuids):
        pdir = prof_dir / "Profiles" / pu.upper()
        pdir.mkdir(parents=True)
        acts = (actions_p1 if i == 0 and actions_p1 is not None else {})
        (pdir / "manifest.json").write_text(
            json.dumps({"Controllers": [{"Actions": acts, "Type": "Keypad"}], "Icon": "", "Name": f"Page {i + 1}"}),
            encoding="utf-8",
        )
    return prof_uuid


class TestHubInstaller(unittest.TestCase):
    def test_discovery_build_and_wire_all_devices(self):
        for dev_id, dev in DEVICES.items():
            for os_name in OS_TARGETS:
                with self.subTest(device=dev_id, os=os_name):
                    with tempfile.TemporaryDirectory() as tmp:
                        tmp_path = Path(tmp)
                        pdir = tmp_path / "ProfilesV3"
                        out_dir = tmp_path / "out"
                        bkp_dir = tmp_path / "backups"

                        # Install 5 of 7 apps + Default Profile + extra custom profile
                        installed_ids = {}
                        for app_id in WORKSPACE_APP_ORDER[:5]:
                            pname = f"{APPS[app_id]['name']} {dev['name']}"
                            installed_ids[app_id] = _make_fake_sdprofile(pdir, pname, dev["model"], page_count=2)

                        def_uuid = _make_fake_sdprofile(
                            pdir,
                            "Default Profile",
                            dev["model"],
                            page_count=1,
                            actions_p1={"0,0": {"UUID": "com.elgato.streamdeck.system.website"}},
                        )
                        extra_uuid = _make_fake_sdprofile(pdir, "StarDeck XL", dev["model"], page_count=1)

                        grouped = discover_installed_profiles(pdir)
                        self.assertIn(dev_id, grouped)
                        matched, default_prof, hub_prof = match_workspace_profiles(grouped[dev_id], dev_id)
                        self.assertEqual(len(matched), 5)
                        self.assertEqual(default_prof.uuid, def_uuid)
                        self.assertIsNone(hub_prof)

                        hub_zip = build_hub_profile(
                            device_id=dev_id,
                            os_name=os_name,
                            installed_for_device=grouped[dev_id],
                            out_dir=out_dir,
                            extra_profile_name="StarDeck XL",
                        )
                        self.assertTrue(hub_zip.exists())

                        # Validate generated Hub archive contains switch actions pointing to local UUIDs
                        with zipfile.ZipFile(hub_zip, "r") as zf:
                            pkg = json.loads(zf.read("package.json"))
                            self.assertEqual(pkg["DeviceModel"], dev["model"])
                            self.assertEqual(pkg["OSType"], OS_TARGETS[os_name]["pkg_os"])

                            root_name = [n for n in zf.namelist() if n.endswith(".sdProfile/manifest.json")][0]
                            base = root_name.rsplit("/manifest.json", 1)[0]
                            root = json.loads(zf.read(root_name))
                            self.assertEqual(root["Name"], f"Workspace Hub {dev['name']}")

                            switch_targets = set()
                            website_count = 0
                            for pu in root["Pages"]["Pages"]:
                                pm = json.loads(zf.read(f"{base}/Profiles/{pu.upper()}/manifest.json"))
                                actions = pm["Controllers"][0]["Actions"]
                                self.assertEqual(len(actions), dev["cols"] * dev["rows"])
                                for a in actions.values():
                                    if a["UUID"] == "com.elgato.streamdeck.profile.rotate":
                                        switch_targets.add(a["Settings"]["ProfileUUID"])
                                    elif a["UUID"] == "com.elgato.streamdeck.system.website":
                                        website_count += 1

                            for expected_uuid in installed_ids.values():
                                self.assertIn(expected_uuid, switch_targets)
                            self.assertIn(extra_uuid, switch_targets)
                            # Missing apps (drive, meet) cleanly fell back to web actions
                            self.assertGreaterEqual(website_count, 2)

                        # Simulate user importing the Hub, then test --wire-return + idempotency
                        hub_uuid = _make_fake_sdprofile(pdir, f"Workspace Hub {dev['name']}", dev["model"], page_count=1)
                        grouped2 = discover_installed_profiles(pdir)
                        changes = wire_hub_return_keys(grouped2[dev_id], dev_id, hub_uuid, backup_dir=bkp_dir)
                        self.assertEqual(sum(1 for c in changes if c.startswith("[wire]")), 6)  # 5 apps + Default

                        # Verify Default Profile kept (0,0) intact and wired Hub at (1,0)
                        d_root = json.loads((pdir / f"{def_uuid}.sdProfile" / "manifest.json").read_text(encoding="utf-8"))
                        dp1 = pdir / f"{def_uuid}.sdProfile" / "Profiles" / d_root["Pages"]["Pages"][0].upper() / "manifest.json"
                        d_acts = json.loads(dp1.read_text(encoding="utf-8"))["Controllers"][0]["Actions"]
                        self.assertEqual(d_acts["0,0"]["UUID"], "com.elgato.streamdeck.system.website")
                        self.assertEqual(d_acts["1,0"]["Settings"]["ProfileUUID"], hub_uuid)

                        # Running a second time must be 100% idempotent
                        changes2 = wire_hub_return_keys(grouped2[dev_id], dev_id, hub_uuid, backup_dir=bkp_dir)
                        self.assertTrue(all(c.startswith("[unchanged]") for c in changes2))

    def test_hardware_revision_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp) / "ProfilesV3"
            _make_fake_sdprofile(pdir, "Google Sheets XL", "20GAT9902", page_count=2)
            _make_fake_sdprofile(pdir, "Google Docs MK2", "20GAA9902", page_count=2)
            grouped = discover_installed_profiles(pdir)
            self.assertIn("xl", grouped)
            self.assertIn("mk2", grouped)


if __name__ == "__main__":
    unittest.main()
