"""Offline tests: python3 -m unittest discover -s chatgpt -p 'test_*.py'."""

import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
import zipfile

from build import build


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = Path(__file__).resolve().parents[1]
        shutil.copytree(source / "chatgpt", self.root / "chatgpt",
                        ignore=shutil.ignore_patterns("build", "__pycache__"))
        shutil.copytree(source / "skills", self.root / "skills")
        self.tools = json.loads((self.root / "chatgpt/tools.json").read_text())

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def skill_files(self, archive):
        with zipfile.ZipFile(archive) as bundle:
            return {name: bundle.read(name) for name in bundle.namelist()}

    def test_overrides_win_and_supporting_files_are_copied(self):
        files = self.skill_files(build(self.root))
        overridden = "skills/roboflow-inference/workflows.md"
        self.assertEqual(files[overridden], (self.root / "chatgpt" / overridden).read_bytes())
        default = "skills/roboflow-universe/SKILL.md"
        self.assertEqual(files[default], (self.root / default).read_bytes())
        script = "skills/roboflow-inference/bin/poll_batch_job.py"
        self.assertEqual(files[script], (self.root / script).read_bytes())
        for name in ("plugin.json", "mcp.json"):
            self.assertIn(name, files)

    def test_cloud_camera_guidance_in_default_and_chatgpt_skills(self):
        files = self.skill_files(build(self.root))
        for name in ("roboflow-inference/SKILL.md", "roboflow-inference/workflows.md",
                     "roboflow-inference/cloud-streaming.md", "roboflow-api-reference/SKILL.md"):
            path = f"skills/{name}"
            for page in ((self.root / path).read_text(), files[path].decode()):
                with self.subTest(path=path):
                    self.assertIn("Cloud Streaming", page)
                    self.assertNotIn("webrtc-gpu-", page)
                    self.assertNotIn("Serverless GPU + WebRTC", page)
                    if name.endswith("workflows.md"):
                        self.assertIn("response.job.id", page)
                        self.assertIn("Never print, log or share the subscription response", page)
                        self.assertIn("`eventsUrl` or `accessToken`", page)
                        self.assertIn("/{jobId}/cancel", page)
                        self.assertNotIn("WebRTC for requested streaming integration code", page)
                        self.assertIn("use Cloud Streaming for managed cameras and Cloud Jobs for recorded files", page)
                    for example in page.split("```python")[1:]:
                        code = example.split("```", 1)[0]
                        if ".webrtc.stream(" in code:
                            self.assertIn("localhost", code)
                            self.assertNotIn("serverless.roboflow", code)

    def test_cloud_streaming_integration_choices(self):
        files = self.skill_files(build(self.root))
        path = "skills/roboflow-inference/cloud-streaming.md"
        self.assertEqual(files[path], (self.root / path).read_bytes())
        guide = files[path].decode("utf-8").replace("\r\n", "\n")
        for entry in ("SKILL.md", "workflows.md"):
            name = f"skills/roboflow-inference/{entry}"
            for text in ((self.root / name).read_text(encoding="utf-8"), files[name].decode("utf-8")):
                self.assertIn("](cloud-streaming.md)", text)

        reference = files["skills/roboflow-api-reference/SKILL.md"].decode("utf-8")
        self.assertIn('`pip install --upgrade "inference-sdk>=1.13.0"`', reference)
        for package in ("roboflow", "roboflow-slim"):
            self.assertIn(f'`pip install --upgrade "{package}>=1.8.0"`', reference)

        self.assertIn("`npm install @roboflow/inference-sdk@^0.5.0`", reference)
        self.assertIn("skill://roboflow/roboflow-inference/cloud-streaming.md", reference)
        management, browser = guide.split("## Browser JavaScript")
        self.assertIn("GET /{workspace}/video-sources/v1", management)
        for scope in ("video-inference-job:create", "video-inference-job:read", "workflow:read",
                      "model:infer", "workspace:read"):
            self.assertIn(f"`{scope}`", management)
        self.assertIn("404, or 403 when adding a camera by URL or publishing a webcam", management)
        folder_keys = next(line for line in management.splitlines() if "With a folder-scoped key" in line)
        for term in ("`processorSize`", "in the key's folders", "`recoveryPolicy`", "inputs and outputs",
                     "watch grant", "live-results.md"):
            self.assertIn(term, folder_keys)
        self.assertIn("streams.list_cloud_video_sources()", management)
        self.assertNotIn("list_cloud_video_sources", browser)
        for term in ("workspace-wide", "manual sizing", "10 minutes", "1 hour", "deployment"):
            self.assertIn(term, management)
        python = management.split("## Python live inference")[1]
        self.assertNotIn("list_cloud_video_sources", python)
        for term in ("cloud.stream(", "session.close()", "session.run()", "await session.run_async()",
                     "workspace-wide", "10 minutes", "1 hour", "cloud.iter_live_results(job_id)",
                     '`pip install --upgrade "inference-sdk>=1.13.0"`',
                     '`pip install --upgrade "inference-sdk[webrtc]>=1.13.0"`', "except `workspace:read`",
                     "always sends `autoSize: true`", "A folder-scoped key gets HTTP 400"):
            self.assertIn(term, python)
        self.assertIn("CloudStreamingClient", reference)
        browser_code, server_code = (block.split("```", 1)[0] for block in browser.split("```js\n")[1:])
        self.assertNotIn("ROBOFLOW_API_KEY", browser_code)
        self.assertNotIn("CloudStreamingClient", browser_code)
        self.assertIn("process.env.ROBOFLOW_API_KEY", server_code)
        for term in ("cloud.createPreviewHandler(", "sessionSecret", "authorize(", "ownerId: req.user.id",
                     "signal: controller.signal", "process.env.SESSION_SECRET"):
            self.assertIn(term, server_code)
        for term in ("connectors.withApiKey", "SESSION_SECRET"):
            self.assertNotIn(term, browser_code)
        self.assertIn("signal: controller.signal", browser_code)
        self.assertIn("await session.done", browser_code)
        self.assertIn("if (sourceId === undefined)", browser_code)
        self.assertIn("source: sourceId ?? webcam", browser_code)
        self.assertIn("webcam?.getTracks()", browser_code)
        self.assertNotIn("source?.getTracks()", browser_code)
        self.assertIn("video.srcObject = null", browser_code)
        self.assertIn("stopButton.onclick = null", browser_code)
        self.assertIn("cloudStreaming.useStream(", browser_code)
        self.assertIn("connectors.withProxyUrl(", browser_code)
        self.assertLess(browser_code.index("controller.abort()"), browser_code.index("await cloudStreaming"))
        for obsolete in ("listCloudVideoSources", "createCloudVideoJob", "followCloudResults"):
            self.assertNotIn(obsolete, guide)

    def test_excluded_skills_are_left_out(self):
        files = self.skill_files(build(self.root))
        self.assertFalse(any(name.startswith("skills/workflow-from-eval/") for name in files))

    def test_package_uses_canonical_mcp_endpoint(self):
        files = self.skill_files(build(self.root))
        servers = json.loads(files["mcp.json"])["mcpServers"]
        self.assertEqual(servers["roboflow"]["url"], "https://mcp.roboflow.com/mcp")

    def test_legacy_or_incorrect_mcp_endpoint_is_rejected(self):
        path = self.root / "chatgpt/plugin/mcp.json"
        configuration = json.loads(path.read_text())
        for url in (
            "https://mcp.roboflow.com/openai/mcp",
            "http://mcp.roboflow.com/mcp",
            "https://mcp.roboflow.com/other/mcp",
        ):
            with self.subTest(url=url):
                configuration["mcpServers"]["roboflow"]["url"] = url
                path.write_text(json.dumps(configuration))
                with self.assertRaisesRegex(ValueError, "one server at https://mcp.roboflow.com/mcp"):
                    build(self.root)

    def test_all_source_skill_links_are_canonical_and_resolve(self):
        for tree in (self.root / "skills", self.root / "chatgpt/skills"):
            for path in tree.rglob("*.md"):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("roboflow://skills/", text, str(path))
                for uri in re.findall(r"skill://roboflow/[A-Za-z0-9_./-]+", text):
                    target = self.root / "skills" / uri.removeprefix("skill://roboflow/")
                    self.assertTrue(target.is_file(), f"{path}: {uri}")

    def test_old_skill_uri_fails(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text() + "\nRead `roboflow://skills/roboflow-inference/SKILL`.\n")
        with self.assertRaisesRegex(ValueError, "old skill address"):
            build(self.root)

    def test_canonical_uri_to_missing_or_excluded_file_fails(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        original = path.read_text()
        for target in ("does-not-exist/SKILL.md", "workflow-from-eval/SKILL.md"):
            with self.subTest(target=target):
                path.write_text(original + f"\nRead `skill://roboflow/{target}`.\n")
                with self.assertRaisesRegex(ValueError, "not in the package"):
                    build(self.root)

    def test_windows_line_endings_still_parse(self):
        for path in (self.root / "skills").rglob("*.md"):
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        build(self.root)

    def test_hidden_tool_name_fails(self):
        hidden = self.tools["hidden"][0]
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text() + f"\nCall `{hidden}` first.\n")
        with self.assertRaisesRegex(ValueError, f"names {hidden}"):
            build(self.root)

    def test_hidden_tool_name_in_any_file_type_fails(self):
        hidden = self.tools["hidden"][0]
        self.write("skills/roboflow-universe/helper.js", f"call('{hidden}')\n")
        with self.assertRaisesRegex(ValueError, f"helper.js:1 names {hidden}"):
            build(self.root)

    def test_hidden_name_inside_a_longer_identifier_is_not_flagged(self):
        hidden = self.tools["hidden"][0]
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text() + f"\nSee `my_{hidden}_helper`.\n")
        build(self.root)

    def test_orphan_override_fails(self):
        self.write("chatgpt/skills/roboflow-universe/missing.md", "Nothing to replace.\n")
        with self.assertRaisesRegex(ValueError, "doesn't have"):
            build(self.root)

    def test_override_of_excluded_skill_fails(self):
        self.write("chatgpt/skills/workflow-from-eval/SKILL.md", "---\nname: x\n---\n")
        with self.assertRaisesRegex(ValueError, "excluded skill"):
            build(self.root)

    def test_unknown_exclusion_fails(self):
        self.write("chatgpt/exclude.txt", "workflow-from-eval\nnot-a-skill\n")
        with self.assertRaisesRegex(ValueError, "not-a-skill"):
            build(self.root)

    def test_link_into_excluded_skill_fails(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text() + "\nSee [evals](../workflow-from-eval/SKILL.md).\n")
        with self.assertRaisesRegex(ValueError, "not in the package"):
            build(self.root)

    def test_reference_link_into_excluded_skill_fails(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text() + "\nSee [evals][ref].\n\n[ref]: ../workflow-from-eval/SKILL.md\n")
        with self.assertRaisesRegex(ValueError, "not in the package"):
            build(self.root)

    def test_malformed_frontmatter_fails(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        text = path.read_text()
        start = text.index("description:")
        end = text.index("\n", start)
        for invalid in ('"unterminated', "foo: bar", "- item", "# comment"):
            with self.subTest(invalid=invalid):
                path.write_text(text[:start] + f"description: {invalid}" + text[end:])
                with self.assertRaisesRegex(ValueError, "frontmatter"):
                    build(self.root)

    def test_skill_name_must_match_folder(self):
        path = self.root / "skills/roboflow-universe/SKILL.md"
        path.write_text(path.read_text().replace("name: roboflow-universe", "name: universe", 1))
        with self.assertRaisesRegex(ValueError, "must match its folder"):
            build(self.root)

    def test_listing_limits_are_enforced(self):
        manifest_path = self.root / "chatgpt/plugin/plugin.json"
        manifest = json.loads(manifest_path.read_text())
        interface = manifest["extensions"]["com.openai"]["interface"]
        interface["shortDescription"] = "x" * 31
        interface["defaultPrompt"] = ["one", "two", "three", "four"]
        interface["brandColorDark"] = "#222222"
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaises(ValueError) as raised:
            build(self.root)
        message = str(raised.exception)
        self.assertIn("shortDescription", message)
        self.assertIn("defaultPrompt", message)
        self.assertIn("brandColorDark", message)

    def test_test_case_tools_must_not_be_hidden(self):
        manifest_path = self.root / "chatgpt/plugin/plugin.json"
        manifest = json.loads(manifest_path.read_text())
        cases = manifest["extensions"]["com.openai"]["review"]["test_cases"]["positive"]
        cases[0]["tools_triggered"] = self.tools["hidden"][0]
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "hidden on /openai/mcp"):
            build(self.root)

    def test_failure_keeps_previous_outputs(self):
        archive = build(self.root)
        provenance = archive.with_suffix(".provenance.json")
        original, original_provenance = archive.read_bytes(), provenance.read_bytes()
        self.write("chatgpt/skills/roboflow-universe/missing.md", "Nothing to replace.\n")
        with self.assertRaises(ValueError):
            build(self.root)
        self.assertEqual(archive.read_bytes(), original)
        self.assertEqual(provenance.read_bytes(), original_provenance)


if __name__ == "__main__":
    unittest.main()
