# Releasing a ChatGPT plugin version

## MCP endpoint migration

The packaged connection now uses `https://mcp.roboflow.com/mcp`. Before publishing
this configuration, deploy and verify
[roboflow-mcp #299](https://github.com/roboflow/roboflow-mcp/pull/299), which selects
widget domains from the calling host rather than the endpoint path. Older server
builds return Claude's widget domain on `/mcp` and are not compatible with this change.
Verify ChatGPT widgets, media, and OAuth on the new URL, then update the published
plugin connection. Existing installations may need refresh/reconnection. This source
change does not publish a plugin or change its bundled skills; use the normal release
process and verify the intended skill contents before producing a submission package.

The server retains same-origin redirects from the old `/openai/mcp` addresses during
migration. Remove those redirects only after the published plugin and installed
connections have moved. See the server PR's migration guide for acceptance checks.

## When you need a new version

The plugin ZIP bundles the skills and the listing. The tools come from the live MCP server.

| Change | New plugin version? |
|---|---|
| New tool, new MCP App, or a changed tool description in roboflow-mcp | No. Deploy roboflow-mcp; ChatGPT sees it after OpenAI's automated checks. |
| A tool hidden on `/openai/mcp` (`surfaces.py`) | Only if a skill in the package names it. Once `chatgpt/tools.json` is updated from `surfaces.py` (step 1), the build fails until the text is fixed. |
| A skill edited, added or removed in `skills/` | Yes. ChatGPT only gets skill text from the ZIP. |
| Listing changes: description, starter prompts, icon, test cases | Yes. |
| Teaching the skills to use a new tool or App | Yes, since that's skill text. The tool itself already works without it. |

Each version needs an OpenAI review, so batch changes into occasional versions. The ChatGPT version in `chatgpt/plugin/plugin.json` is independent of the Claude Code, Codex and Cowork versions; don't bump or align them together.

## Overview

| Step | Who |
|---|---|
| Ask an agent (Claude Code or Codex) in this repo: "prepare version X of the ChatGPT plugin following `chatgpt/RELEASE.md`" | You |
| Steps 1 to 6 below, ending in a PR | The agent |
| Review and merge the PR (CI validates the package) | You |
| Step 7: build the ZIP from the merge commit | The agent or you |
| Step 8: upload, publish, record the outcome in `CHANGELOG.md` | You |

The checks in `chatgpt/build.py` are plain Python with fixed rules; they run in CI and locally. The agent handles what needs judgment: rewriting text, reviewing content, writing release notes.

## Steps for the agent

### 1. Refresh the hidden tool list

Open `src/roboflow_mcp/core/surfaces.py` on the `main` branch of the roboflow-mcp repo and read `hidden_tools` in `OPENAI_SURFACE`. If it differs from `hidden` in `chatgpt/tools.json`, replace the list (sorted) and set `mcp_commit` to the roboflow-mcp commit you read it from. Make sure that commit is deployed, since ChatGPT sees the deployed server.

### 2. Carry over default changes

Take the "Skills baseline" commit of the latest version in `CHANGELOG.md` and list what changed in the default skills since then:

```bash
git diff --stat <baseline>..HEAD -- skills/
```

For every changed file that has a version in `chatgpt/skills/`, bring the relevant change into the ChatGPT version. New skills are included automatically unless they are listed in `chatgpt/exclude.txt`.

### 3. Build and fix

```bash
python3 chatgpt/build.py
```

- For each hidden tool the build reports, rewrite that passage in the ChatGPT version of the file (create it in `chatgpt/skills/` by copying the default file first). Describe a flow that uses visible tools.
- If a skill's whole flow depends on hidden tools, add it to `chatgpt/exclude.txt` instead.
- Check that every tool the ChatGPT package names still exists. A stale name is usually wrong for every client, so fix it in `skills/`.

### 4. Review the content

Read the assembled skills in `chatgpt/build/` against the [OpenAI plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines):

- No API keys in URLs, command arguments or code literals. Use the `ROBOFLOW_API_KEY` environment variable.
- No creating API keys unless the user asks for one.
- No plan tables, prices, upgrade prompts or purchase paths. Factual explanations of credits are fine.
- No comparative or unverifiable claims.

Fix problems in `skills/` when they're wrong for every client, otherwise in `chatgpt/skills/`.

### 5. Version and notes

- Bump `version` in `chatgpt/plugin/plugin.json`. Never reuse a version number for a different package.
- Update `extensions.com.openai.publication.release_notes` in `plugin.json` with what changed for users.
- Add an entry to `chatgpt/CHANGELOG.md` with the status, the user-facing changes, the skills baseline (the commit you diffed against in step 2), and the roboflow-mcp commit in `tools.json`.

### 6. Check the review material

- Run each positive test case in `plugin.json` with a dedicated reviewer account and confirm the result matches `expected_behavior`.
- Confirm each negative test case leaves the plugin unused.
- Confirm the demo recording still matches the plugin.
- Confirm the tools in the test cases exist on production `/openai/mcp`. The build only checks that they aren't hidden.

Reviewer credentials go only in the OpenAI dashboard, never in the repo.

Then open a PR with the changes. CI builds and validates the package.

### 7. Build after merge

After the PR is merged, tag its commit as `chatgpt-v<version>` and push the tag.
The **Plugin releases** workflow verifies the version, tests and builds the
package, and attaches the ZIP and provenance to a draft GitHub release. See
[`release/README.md`](../release/README.md) for commands. Use those artifacts
for submission so the uploaded ZIP matches the recorded commit and checksum.

Alternatively, build from a clean checkout of the merge commit:

```bash
python3 chatgpt/build.py --commit "$(git rev-parse HEAD)"
```

The ZIP and its provenance file land in `chatgpt/build/`.

### 8. Submit and record

A person uploads `chatgpt/build/roboflow-chatgpt-<version>.zip` in the OpenAI dashboard, waits for the review and clicks **Publish plugin**. Then update the version's entry in `chatgpt/CHANGELOG.md` with the outcome (submitted, approved, published, or rejected with the reason), and set its "Skills baseline" to the merge commit the ZIP was built from, with the `package_sha256` from the provenance file. The next version diffs from that baseline.

## Check a listing-only change offline

Build the candidate with `python chatgpt/build.py` to validate its manifest and skills.
Use ZIPs from the publisher dashboard for comparison. Keep downloads outside the repo.

```sh
python chatgpt/check_listing_update.py published.zip candidate.zip --pending pending.zip
```

Use `--no-pending` only after checking that the dashboard has no draft.
Exit 1 flags version conflicts or changes beyond the descriptions, starter prompts and release notes.
Exit 2 means an input could not be checked. For an intentional endpoint migration or skill
change, review it as a separate package change. Review pending copy and preserve any
approved edits manually. This check neither contacts the host nor publishes anything.
