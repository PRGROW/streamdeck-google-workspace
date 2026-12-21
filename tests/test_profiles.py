"""Automated validation suite for all generated Google Workspace Stream Deck profiles."""

from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image

from generator.apps import APPS
from generator.keycodes import MOD_ALT, MOD_CMD, MOD_CTRL, MOD_SHIFT
from generator.profile_builder import DEVICES, OS_TARGETS, build_single_profile


class TestProfileGeneration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out_dir = Path(cls.tmp.name)
        cls.icon_cache = {}
        cls.built = {}
        for os_name in OS_TARGETS:
            for dev_id in DEVICES:
                for app_id in APPS:
                    path = build_single_profile(
                        app_id=app_id,
                        device_id=dev_id,
                        os_name=os_name,
                        out_dir=cls.out_dir,
                        icon_cache=cls.icon_cache,
                    )
                    cls.built[(app_id, dev_id, os_name)] = path

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_expected_count(self):
        self.assertEqual(len(self.built), len(APPS) * len(DEVICES) * len(OS_TARGETS))
        self.assertEqual(len(self.built), 24)

    def test_all_profiles_valid_v3_structure(self):
        for (app_id, dev_id, os_name), zip_path in self.built.items():
            dev = DEVICES[dev_id]
            os_cfg = OS_TARGETS[os_name]
            expected_pages = len(APPS[app_id]["layouts"][dev_id])

            with self.subTest(app=app_id, device=dev_id, os=os_name):
                self.assertTrue(zip_path.exists())
                with zipfile.ZipFile(zip_path, "r") as zf:
                    names = set(zf.namelist())
                    self.assertIn("package.json", names)
                    self.assertIn("Profiles/", names)

                    pkg = json.loads(zf.read("package.json"))
                    self.assertEqual(pkg["DeviceModel"], dev["model"])
                    self.assertEqual(pkg["OSType"], os_cfg["pkg_os"])
                    self.assertEqual(pkg["FormatVersion"], 1)

                    root_manifests = [n for n in names if n.startswith("Profiles/") and n.endswith(".sdProfile/manifest.json")]
                    self.assertEqual(len(root_manifests), 1)
                    root_path = root_manifests[0]
                    base = root_path.rsplit("/manifest.json", 1)[0]

                    root = json.loads(zf.read(root_path))
                    self.assertEqual(root["Version"], "3.0")
                    self.assertEqual(root["Device"]["Model"], dev["model"])
                    self.assertTrue(len(root["Device"]["UUID"]) >= 32)
                    self.assertEqual(root["Pages"]["Current"], "00000000-0000-0000-0000-000000000000")
                    self.assertEqual(len(root["Pages"]["Pages"]), expected_pages)

                    # Default page manifest must exist
                    default_manifest = f"{base}/Profiles/{root['Pages']['Default'].upper()}/manifest.json"
                    self.assertIn(default_manifest, names)

                    for page_uuid in root["Pages"]["Pages"]:
                        p_base = f"{base}/Profiles/{page_uuid.upper()}"
                        p_manifest_path = f"{p_base}/manifest.json"
                        self.assertIn(p_manifest_path, names)
                        pm = json.loads(zf.read(p_manifest_path))
                        actions = pm["Controllers"][0]["Actions"]
                        self.assertEqual(len(actions), dev["cols"] * dev["rows"])

                        for col in range(dev["cols"]):
                            for row in range(dev["rows"]):
                                coord = f"{col},{row}"
                                self.assertIn(coord, actions)
                                act = actions[coord]

                                # Verify image asset exists and is 144x144 PNG
                                img_rel = act["States"][0]["Image"]
                                img_zip = f"{p_base}/{img_rel}"
                                self.assertIn(img_zip, names)
                                im = Image.open(BytesIO(zf.read(img_zip)))
                                self.assertEqual(im.size, (144, 144))

                                # Verify hotkey schema integrity
                                if act["UUID"] == "com.elgato.streamdeck.system.hotkey":
                                    hks = act["Settings"]["Hotkeys"]
                                    self.assertEqual(len(hks), 4)
                                    h0 = hks[0]
                                    expected_mods = (
                                        (MOD_SHIFT if h0["KeyShift"] else 0)
                                        | (MOD_CTRL if h0["KeyCtrl"] else 0)
                                        | (MOD_ALT if h0["KeyOption"] else 0)
                                        | (MOD_CMD if h0["KeyCmd"] else 0)
                                    )
                                    self.assertEqual(h0["KeyModifiers"], expected_mods)
                                    self.assertEqual(h0["NativeCode"], h0["VKeyCode"])
                                    self.assertGreaterEqual(h0["VKeyCode"], 0)
                                    self.assertGreater(h0["QTKeyCode"], 0)

    def test_windows_vs_macos_hotkeys_differ_properly(self):
        # Verify Undo (Ctrl+Z on Windows vs Cmd+Z on macOS) in Sheets XL
        def get_undo_hk(os_name):
            with zipfile.ZipFile(self.built[("sheets", "xl", os_name)], "r") as zf:
                root_path = [n for n in zf.namelist() if n.endswith(".sdProfile/manifest.json")][0]
                base = root_path.rsplit("/manifest.json", 1)[0]
                root = json.loads(zf.read(root_path))
                p1 = root["Pages"]["Pages"][0].upper()
                pm = json.loads(zf.read(f"{base}/Profiles/{p1}/manifest.json"))
                return pm["Controllers"][0]["Actions"]["2,0"]["Settings"]["Hotkeys"][0]

        win_undo = get_undo_hk("windows")
        mac_undo = get_undo_hk("macos")

        self.assertTrue(win_undo["KeyCtrl"])
        self.assertFalse(win_undo["KeyCmd"])
        self.assertEqual(win_undo["VKeyCode"], 90)  # Win32 VK_Z

        self.assertTrue(mac_undo["KeyCmd"])
        self.assertFalse(mac_undo["KeyCtrl"])
        self.assertEqual(mac_undo["VKeyCode"], 0x06)  # macOS kVK_ANSI_Z
        self.assertEqual(mac_undo["QTKeyCode"], 90)   # Qt::Key_Z


if __name__ == "__main__":
    unittest.main()
