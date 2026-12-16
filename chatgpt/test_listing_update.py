import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_listing_update import compare


class ListingUpdateTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def package(self, version, *, server="/mcp", skill=None, name="roboflow"):
        path = self.root / f"{version}-{len(list(self.root.iterdir()))}.zip"
        interface = {"shortDescription": f"Vision {version}", "defaultPrompt": ["Label images"]}
        manifest = {"version": version, "name": name,
                    "extensions": {"com.openai": {"interface": interface}}}
        with ZipFile(path, "w") as archive:
            archive.writestr("plugin.json", json.dumps(manifest))
            archive.writestr("mcp.json", json.dumps({"mcpServers": {"roboflow": {"url": server}}}))
            if skill:
                archive.writestr("skills/label/SKILL.md", skill)
        return path

    def test_copy_only(self):
        self.assertEqual(compare(self.package("1.1.9"), self.package("1.1.10")), [])

    def test_conflict_with_draft(self):
        result = compare(self.package("1.0.0"), self.package("1.0.1"), self.package("1.0.1"))
        self.assertEqual(result, ["pending: use a newer version than 1.0.1"])

    def test_detects_endpoint_and_bundle_changes_without_printing_contents(self):
        result = compare(self.package("1.1.1", server="/openai/mcp"),
                         self.package("1.1.0", skill="private", name="changed"))
        self.assertEqual(len(result), 4)
        self.assertNotIn("private", str(result))
        self.assertNotIn("/openai", str(result))

    def test_same_skill_name_different_contents(self):
        self.assertEqual(compare(self.package("1.1.1", skill="abc"), self.package("1.1.2", skill="def")),
                         ["published: 1 bundled skill files differ"])
