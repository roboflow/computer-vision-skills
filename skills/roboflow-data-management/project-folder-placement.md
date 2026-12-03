# Project folder placement

Before creating a project, call `folders_list` without `folder_id` to see the folders visible to the current credential. Its empty result means no folders are visible to this credential; it does not prove the workspace has none. Choose the destination with the user if their intended folder is unclear. Use the returned folder `id`, not its name, as `projects_create(folder_id=...)`. Folder placement and annotation groups are separate: still check `projects_list` and `trash_list` for an existing `annotation` value before creating a new group.

A folder-scoped key can create in its authorized folders, including subfolders. If it has exactly one root folder, omitting `folder_id` places the project there. If it has several roots, pass a visible folder explicitly. For a workspace-wide key, omission requests the workspace root; that placement may be restricted by workspace settings or the key creator's permissions. Use an explicit visible folder when root placement is not allowed.

Keep the platform's refusal distinct:

- **403:** The folder is outside the credential's scope, a key with several roots needs an explicit folder, or root placement is restricted. Inspect `folders_list`, select an authorized destination with the user, and pass its id. Do not retry at the root blindly.
- **409:** The requested folder is missing, deleted, being deleted, from another workspace, or cannot hold projects; the sole default folder may also have become unusable. Refresh `folders_list` and choose another visible, valid destination before retrying. If none is available, report the refusal.
