# Roboflow API Key Management

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer its `api_keys_*` tools over raw REST calls — they handle auth and typed responses for you. The REST patterns below stay relevant if you're not using MCP.

Base URLs:
- Production: `https://api.roboflow.com`
- Staging: `https://api.roboflow.one`

**Auth for management endpoints:** use `Authorization: Bearer` with a private API key from `ROBOFLOW_API_KEY` or an authorized OAuth token, or use the MCP connection's existing credential. Never put a private key in a URL or command argument. The workspace publishable key (`rf_<workspaceId>`) is not accepted; a scoped private key needs the relevant `api-key:*` scopes.

Keys are addressed by their non-secret `keyId` field. Secret key values are **never returned** by any list or get endpoint — they are shown exactly once, in the response from the create endpoint (or from the roll endpoint, which mints a replacement).

## Publishable vs. Private Keys

| | Publishable Key | Private API Key |
|---|---|---|
| Format | `rf_<workspaceId>` | opaque secret string |
| Secret? | No — safe to expose in client-side / browser code | Yes — treat like a password |
| Retrieval | `GET /:workspace/api-keys/publishable` | Created via POST (or rolled); secret shown once |
| Lifecycle | Fixed per workspace; cannot be created or revoked | Can be created, disabled, and revoked |
| Capabilities | Inference and model download on workspace models only | Full API access (scoped by the key's own scopes) |
| Typical use | Browser/edge inference via `roboflow.js` / inferencejs | Server-side automation, CI/CD, MCP tools |

The publishable key grants inference and model-download access on that workspace's models to **anyone who holds it** — treat it accordingly (it's not a secret, but scope it to what you actually publish). Use a scoped private key for any server-side operation.

## REST Endpoints

### List API Keys

```
GET /:workspace/api-keys
```

Query params: `includeDisabled` (bool), `includeFolders` (bool)

Returns non-secret key metadata visible to this caller. The secret value is never included. Results can omit hidden, revoked, disabled (unless requested), and out-of-scope folder keys; an empty list does not prove that no key exists.

```bash
curl --config - "https://api.roboflow.com/my-workspace/api-keys" <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response:

```json
{
  "apiKeys": [
    {
      "keyId": "abc123",
      "name": "CI pipeline",
      "prefix": "rf_ci_",
      "scopes": ["image:read", "image:create"],
      "folderIds": [],
      "default": false,
      "protected": true,
      "disabled": false,
      "created_on": "2024-01-15T10:30:00Z",
      "created_by": "user@example.com",
      "rotationDueAt": "2025-01-15T10:30:00Z",
      "owners": ["user-uid-1"],
      "customMetadata": {}
    }
  ],
  "publishableKey": "rf_myworkspaceid"
}
```

### Get a Single Key

```
GET /:workspace/api-keys/:keyId
```

```bash
curl --config - "https://api.roboflow.com/my-workspace/api-keys/abc123" <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response: `{ "apiKey": { ...same fields as above... } }`

`rotationDueAt` is the rotation due date a person set on the key, `null` until then. Setting it opts the key into the platform's rotation reminder email, sent once to the key's `owners` 15 days before the date (to every member who can roll the key when `owners` is empty). `owners` are member uids who can roll the key; `GET /:workspace/api-keys/owner-candidates` lists who qualifies. Both are set on create, PATCH and roll, and need the **Advanced API Keys** plan feature. Rolling a key moves the date forward by the old key's own interval (capped at a year) and keeps the owners, unless the roll sets them. The MCP tools return the same values as `rotation_due_at` and `owners`.

### List Owner Candidates

```
GET /:workspace/api-keys/owner-candidates?keyId=abc123
GET /:workspace/api-keys/owner-candidates?folderIds=folder1,folder2
GET /:workspace/api-keys/owner-candidates
```

The members who can roll a key and so may be its `owners`: an existing key named by `keyId`, or one about to be created in `folderIds` (omit both for a workspace-wide key). Each entry carries `uid`, `name` and `email`. Takes `api-key:create` or `api-key:update` and Advanced API Keys; the caller must be able to grant the folders, as on create.

Response: `{ "members": [{ "uid": "user-uid-1", "name": "Ada", "email": "ada@example.com" }] }`

### Get Publishable Key

```
GET /:workspace/api-keys/publishable
```

```bash
curl --config - "https://api.roboflow.com/my-workspace/api-keys/publishable" <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response: `{ "publishableKey": "rf_myworkspaceid" }`

### Create a Key

```
POST /:workspace/api-keys
```

Body fields (all optional):

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Human-readable label |
| `scopes` | string[] or null | Scope strings to grant (or `role:<name>` presets). Omit to inherit the calling credential's scopes; `null` for full access (if the caller has it); `[]` for no abilities |
| `folderIds` | string[] | Restrict key to specific folders (requires Advanced API Keys). Omit to inherit the caller's folder access; an unscoped caller then creates a workspace-wide key |
| `customMetadata` | object | Arbitrary key-value metadata |
| `protected` | bool | Mark as protected (cannot be disabled/revoked without dashboard action) |
| `rotationDueAt` | string | ISO date or date-time (UTC) the key is due to be rotated; must be in the future. Opts the key into the rotation reminder email |
| `owners` | string[] | Member uids reminded 15 days before the date; each must be able to roll the key (see owner candidates). Omitted, an OAuth caller who can roll the key becomes the owner; an API-key caller stores none |

`scopes`, `folderIds`, `customMetadata`, `rotationDueAt` and `owners` require the **Advanced API Keys** plan feature. A new key can never exceed the caller's own abilities.

**Who can create keys.** The acting credential may create keys only if it is **unscoped** (full access) or was granted the `api-key:create` scope; an OAuth token also needs the `create_api_key` permission. On workspaces with **Advanced API Keys**, new keys created from the dashboard are **scoped** (not full access) and `api-key:create` is **off by default** — include it explicitly only if the key must manage keys.

**Secret access under media restrictions.** When the Data Sensitivity feature is on, or the workspace has previously restricted media even if the feature is now off, a non-admin OAuth caller also needs **Manage Data Sensitivity** (`manage_data_sensitivity`) to receive the new key value. Staff admins are exempt from this secret-access check. Current auth-group coverage does not replace the permission. This is separate from `create_api_key`, `api-key:create`, the caller's scope and folder limits, and the Advanced API Keys plan feature. The API returns a 403 from this check **before creating a key**, with no new secret. Report the missing permission and ask an authorized administrator to review access. Do not retry by dropping requested scopes, broadening key access, or switching credentials to bypass the refusal.

**Scopes are stored as explicit leaves.** A section name (e.g. `model`) or a `role:<name>` preset is expanded to its current leaf scopes at create time, so a key never auto-gains an ability added to that group later — request the new scope explicitly when you need it.

**Agents: scope to least privilege.** When you create a key on a workspace that has **Advanced API Keys**, pass an explicit `scopes` array covering only the abilities the key needs (e.g. `["image:create"]` for an upload-only key). Without Advanced API Keys, explicit scopes and folder restrictions are unavailable, but omitted fields still inherit the caller's scopes and folder access. An unscoped caller therefore creates a full-access key by omission; tell the user before creating one and explain that custom scoped keys require the Enterprise feature.

**A workspace-wide key** (explicit empty `folderIds`, or omitted `folderIds` for a workspace-wide caller) requires access to **all** folders. Otherwise inherit the caller's folder limits or, with Advanced API Keys, pass specific `folderIds` the caller can access.

Before creating a key, tell the user its intended name, effective scopes and folder access (including inherited access when arguments are omitted), and any protection, rotation date and owners. Obtain authorization for creating the credential and any shared access it grants, especially if an unscoped caller would create a full-access workspace key.

```bash
curl -X POST --config - "https://api.roboflow.com/my-workspace/api-keys" \
  -H "Content-Type: application/json" \
  -d '{"name": "read-only ingest", "scopes": ["image:read"]}' <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response (201):

```json
{
  "keyId": "abc123",
  "key": "rf_ACTUAL_SECRET_VALUE",
  "name": "read-only ingest",
  "scopes": ["image:read"],
  "folderIds": [],
  "protected": false,
  "publishableKey": "rf_myworkspaceid"
}
```

**The `key` field in this response is the only time the secret is ever exposed.** Store it immediately (e.g. in a secrets manager); it cannot be retrieved again. For MCP, check that both `key_id` and `key` are non-empty before reporting a usable new key. A missing or empty secret is an uncertain result, not proof that creation failed.

If the create response is lost or unclear, do not assume that no key was minted and do not create another one blindly. With separate key-read access (a scoped credential needs `api-key:read`; OAuth also needs `view_workspace_api_keys` to list or `get_api_key` to get), inspect masked metadata using `api_keys_list` or `api_keys_get` and reconcile the returned `key_id` with the intended key. These reads never reveal the secret, and a filtered or empty list cannot prove that no new key exists. If the reads are unavailable or inconclusive, ask an authorized administrator to inspect **Workspace Settings > API Keys** at `https://app.roboflow.com/{workspace}/settings/api` before deciding whether to revoke an orphan and create an approved replacement.

### Update a Key

```
PATCH /:workspace/api-keys/:keyId
```

Body fields (all optional — send only the fields you want to change):

| Field | Type | Notes |
|-------|------|-------|
| `name` | string | Rename the key |
| `scopes` | `string[] \| null` | Replace the key's scopes (tri-state — see below). Requires Advanced API Keys |
| `customMetadata` | object | Replace the key's metadata. Requires Advanced API Keys |
| `protected` | bool | Set to `true` only — unprotect is dashboard-only |
| `disabled` | bool | Temporarily disable or re-enable. Requires Advanced API Keys |
| `rotationDueAt` | `string \| null` | Set the rotation due date (future ISO date or date-time), or `null` to clear it and stop the reminder. Requires Advanced API Keys |
| `owners` | string[] | Replace the members reminded about the key; newly added uids must be able to roll it. Requires Advanced API Keys |

**The three states of `scopes`** (PATCH replaces, so omitting the field leaves scopes unchanged):

- **Omitted** - the key's existing scopes are left unchanged.
- **`null`** - the key becomes **full access** (unscoped). Use this to widen a scoped key back to full access; the caller must itself hold full access to grant it.
- **`[]`** (empty array) - the key stays a valid credential but has **no abilities**.
- **`["model:infer", ...]`** - **replaces** the scopes with exactly this set (a section name like `model` expands to all of that section's scopes).

Sending `scopes` (including `[]` or `null`), `customMetadata`, or `disabled` requires the **Advanced API Keys** plan feature.

```bash
curl -X PATCH --config - "https://api.roboflow.com/my-workspace/api-keys/abc123" \
  -H "Content-Type: application/json" \
  -d '{"name": "renamed key", "disabled": true}' <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response: `{ "apiKey": { ...updated fields... } }`

Note: `protected: true` can be set via API, but removing the protected flag requires the dashboard. Attempting to disable or revoke a protected key returns 409.

### Revoke a Key

```
DELETE /:workspace/api-keys/:keyId
```

```bash
curl -X DELETE --config - "https://api.roboflow.com/my-workspace/api-keys/abc123" <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response: `{ "status": "revoked", "keyId": "abc123" }`

Revocation is permanent. If you might need to re-enable the key later, use `PATCH` with `disabled: true` instead.

Disable and revoke both fail with `409` on a key that backs a dedicated deployment, because the deployment would be paused. Roll the key instead.

### Roll a Key

```
POST /:workspace/api-keys/:keyId/roll
```

**Before an unapproved roll:**

1. Identify the target by its non-secret `keyId`. If key-read access permits, use `api_keys_get(key_id)` to compare its masked prefix, name and folder metadata with the dashboard row; a name alone is not a unique identifier. Ask an authorized administrator to confirm the exact key if the match is unclear.
2. Inventory scripts, CI and services using the old secret. An authorized user can review the key's **Roll** confirmation in **Workspace Settings > API Keys** at `https://app.roboflow.com/{workspace}/settings/api`. Its dependency warning can show dedicated deployments, billing folders, Edge devices, the workspace default key and recent API traffic. Check batch automations using the key separately. A partial or failed lookup does not prove that no consumers exist. This app-session lookup is not an MCP `api_keys_*` tool; ask an authorized administrator to inspect it when you cannot.
3. Tell the user that a successful roll creates a replacement key and immediately invalidates the old secret. Dedicated deployments and batch automations using the old key are repointed; other clients need the replacement secret, which appears only in the roll response. Folder billing attribution, the workspace default key and any Edge device credentials can also be affected. Obtain authorization for this shared change before calling the tool or endpoint. A roll is not a way to recover a secret missed in an earlier response.

```bash
curl -X POST --config - "https://api.roboflow.com/my-workspace/api-keys/abc123/roll" <<EOF
header = "Authorization: Bearer $ROBOFLOW_API_KEY"
EOF
```

Response: `{ "keyId": "def456", "key": "<new secret, shown once>", "name": "...", "scopes": null, "folderIds": [], "protected": false, "disabled": false, "revokedKeyId": "abc123" }`

On success, rolling revokes the old key and mints a replacement with the same name, scopes, folders, protection and disabled state; only the secret changes. The old `keyId` is retired and the response's `keyId` is the replacement handle. Dedicated deployments anchored on the old key and batch automations using its prefix are moved onto the replacement; a workspace default flag on the old key is transferred if it still owns that flag at commit time. The new secret is shown only in this successful response. For MCP, confirm non-empty replacement `key_id` and `key`, and compare `revoked_key_id` with the requested old `key_id`, before reporting a usable replacement. The MCP adapter fills in the requested old handle if the API omits `revokedKeyId`, so that field alone does not prove retirement. Treat missing or inconsistent replacement fields as an uncertain result. Protected keys cannot be rolled.

A scoped caller needs both `api-key:revoke` and `api-key:create`; an unscoped credential has those abilities. OAuth also needs **both** `revoke_api_key` and `create_api_key` permissions. The Manage Data Sensitivity secret-access rule described under Create applies separately to roll. A 403 from that rule happens **before roll mutation**: no replacement is minted and the old key is not retired. Report it and seek an authorized administrator; do not switch credentials, broaden scopes or retry the roll as a workaround. Other permission, folder, scope and plan refusals have their own causes.

A 409 can mean the key is protected, already rolling, already rolled, or disabled while backing a dedicated deployment; read the API's reason before choosing a next step. A protected key requires dashboard unprotection. A disabled deployment-backed key must be re-enabled, or its folder's usage resumed, before an authorized roll can proceed. An in-flight conflict may be marked `retryable`, but reconcile state before another attempt.

An MCP 404 during roll can mean the old `key_id` is not available in this workspace **or** that the credential lacks `api-key:revoke` or `api-key:create`. Verify the workspace, non-secret handle and permissions before concluding the key is absent. A create 404 can likewise reflect missing `api-key:create` or workspace access.

If the roll response is missing or ambiguous, or the API reports that a deployment repoint failed, inspect masked key state and the consumers above before doing anything else. A repoint failure can leave a **replacement key active** because a deployment may already use it, even when the API says the old key was not rolled; a failed response is not proof that no key was minted. `api_keys_list` and `api_keys_get` require separate key-read access: a scoped credential needs `api-key:read`, and OAuth needs the applicable `view_workspace_api_keys` or `get_api_key` permission. They return no secret; list may omit disabled keys unless requested, and both reads are restricted by key visibility and folder access. An empty or filtered result cannot establish that no replacement exists. Have an authorized administrator inspect **Workspace Settings > API Keys** at `https://app.roboflow.com/{workspace}/settings/api` and reconcile the old and replacement handles, deployments, automations and other consumers if these reads cannot resolve the state. Never blindly repeat a roll, even if an error is marked retryable, or promise recovery of an uncaptured secret.

The replacement stays on the old key's rotation schedule: `rotationDueAt` moves forward by the old key's own interval and `owners` carry over. An optional JSON body `{ "rotationDueAt": "...", "owners": [...] }` sets them for the replacement instead, read as on PATCH.

## OAuth Scopes for Key Management

When using a scoped key or OAuth token to manage other keys, the caller's token needs one or more of these scopes:

| Scope | Grants |
|-------|--------|
| `api-key:read` | List and get key metadata |
| `api-key:create` | Create new keys |
| `api-key:update` | Rename, scope, disable keys |
| `api-key:revoke` | Delete keys permanently; with `api-key:create`, roll them |

## MCP Tools

If you're using the Roboflow MCP server, prefer these tools over raw REST calls:

| Tool | Description |
|------|-------------|
| `api_keys_list` | List caller-visible, masked key metadata for a workspace; optional `include_disabled` and `include_folders` |
| `api_keys_get` | Get masked metadata by the required non-secret `key_id` |
| `api_keys_get_publishable` | Get the workspace publishable key |
| `api_keys_owner_candidates` | List the members who may be a key's `owners` (an existing key, or one about to be created) |
| `api_keys_create` | Create a key; requires `name`, and accepts optional `scopes`, `folder_ids`, `custom_metadata`, `protected`, `rotation_due_at` and `owners`. Omitted `scopes` and `folder_ids` inherit the caller's access; the response returns `key_id` and the one-time `key` secret |
| `api_keys_update` | Rename, re-scope, update metadata, or set the rotation due date and owners |
| `api_keys_protect` | Mark a key as protected (no unprotect tool by design) |
| `api_keys_disable` | Temporarily disable a key (reversible) |
| `api_keys_revoke` | Permanently revoke a key |
| `api_keys_roll` | Roll a key by required old `key_id`; optional `rotation_due_at` and `owners`. On success returns the replacement `key_id`, one-time `key` secret and old `revoked_key_id` |

There is intentionally no tool to unprotect a key. Removing the protected flag requires a deliberate dashboard action, to prevent accidental exposure.

## Python CLI

The `roboflow` Python package exposes an `api-key` subcommand:

```bash
# List all keys
roboflow api-key list

# Get a specific key's metadata
roboflow api-key get KEY_ID

# Create a key (capture the secret immediately)
roboflow --json api-key create "my-key-name" | jq -r .key

# Create a scoped key
roboflow --json api-key create "ci-read-only" --scope image:read --scope model:infer | jq -r .key

# Rename a key
roboflow api-key update KEY_ID --name "new name"

# Disable a key (reversible)
roboflow api-key disable KEY_ID

# Mark a key as protected
roboflow api-key protect KEY_ID

# Get the workspace publishable key
roboflow api-key publishable

# Permanently revoke a key
roboflow api-key revoke KEY_ID
```

## Best Practices

### Least-privilege scoping

Only grant the scopes a key actually needs. A key used exclusively to upload images should have `image:create` — not a full unrestricted key. This limits the blast radius if the key is compromised.

```bash
# Good: scoped to what CI actually needs
roboflow --json api-key create "github-actions-upload" \
  --scope image:create --scope image:annotate | jq -r .key
```

### Protect production keys

Mark any key used in production workloads as `protected` immediately after creation. Protected keys cannot be accidentally disabled or revoked via API — only via a deliberate dashboard action.

```bash
# Protect a key after creating it
roboflow api-key protect KEY_ID
```

### Never commit secrets

Store the API key in a `.gitignore`'d `.env` file or a secrets manager. The key value is returned only once, on create or roll. If you miss the response, inspect masked key state first as described above; an authorized replacement and cleanup may be needed after the affected consumers are known.

```bash
# .env (never commit this file)
ROBOFLOW_API_KEY=rf_...
```

### Rotate keys safely

1. Create a new key with the same scopes as the key being rotated.
2. Deploy the new key to all consumers.
3. Verify the new key is working.
4. Revoke the old key.

This zero-downtime rotation avoids service interruptions.

To find which keys are due, read `rotationDueAt` on the list response (`rotation_due_at` from `api_keys_list`): it is the date a person set, `null` until then. The dashboard flags dated keys 30 days ahead and as overdue past the date, and warns about active keys with no date. Set a date (a year after creation is the usual choice) and `owners` so the platform emails the right people 15 days before.

If the key has leaked, speed matters more than zero downtime: after identifying affected consumers and obtaining authorization for the shared change, roll it (`POST .../api-keys/:keyId/roll` or `api_keys_roll`). On success the old secret stops working immediately, the replacement carries the same identity, and any dedicated deployment on the key follows it.

### Prefer disable over revoke when unsure

`PATCH { "disabled": true }` is reversible. `DELETE` is permanent. If you're not certain a key is safe to remove (e.g. you're not sure all consumers have been updated), disable first and revoke after confirming.

### The secret is shown exactly once

The `key` field in the create response, and in the successful roll response, is the only time the plaintext secret appears. Copy it to your secrets manager immediately. There is no "show secret again" endpoint. If the result is uncertain, reconcile masked metadata and consumer state before arranging any approved replacement; list/get cannot recover the secret.
