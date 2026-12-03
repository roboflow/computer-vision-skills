# Hugging Face Parquet ZIP imports

Use the data-management skill's MCP upload flow for a user-selected ZIP containing Hugging Face `.parquet` shards. `image_upload_files(project_id, files)` takes the ZIP as its single host-supplied `files` item. With `image_upload(project_id, ...)`, the client PUTs the ZIP to the returned signed URL. Poll `image_upload_status(task_id)` to `completed` or `failed` after either flow. The importer reads each Parquet file whole, so each file must be at most 500 MiB. Each row must contain embedded Image bytes; a path-only image reference is insufficient.

## Supported schemas

- **Object detection:** An Image column (a struct with `bytes` and optional `path`) plus an objects-style column with `bbox` or `bboxes` and a category field. The objects column can be a struct of lists or a list of structs. Bounding boxes can use pixel or normalized coordinates. The importer infers COCO `[x, y, width, height]` or corner `[x_min, y_min, x_max, y_max]` coordinates from all boxes in a file. If both fit, it assumes COCO and warns; convert a corner-format dataset before importing it in that case.
- **Single-label classification:** The Image column plus a scalar `label` or `labels` column holding a ClassLabel ID or string. One other ClassLabel column is also accepted. A row without a label imports as an unlabeled image with a warning. If numeric IDs have no ClassLabel names in the Hugging Face metadata, the IDs become class names and the result warns. Multi-label lists are unsupported.

The Parquet file's path inside the ZIP sets its rows' split when it contains a `train`/`training`, `valid`/`validation`/`val`, or `test`/`testing` folder. A shard name such as `data/train-00000-of-00003.parquet` also sets the split. Otherwise the upload's `split` argument applies.

## Check the import result

Inspect `result.warnings` even when status is `completed`. A `parserError` can identify an unsupported schema, an unreadable or oversized Parquet file, or skipped rows with missing, oversized or unsupported image bytes or malformed bounding boxes. A `parserWarning` can explain the inferred box format, unnamed class IDs or unlabeled classification rows. Other rows and files may still import; a ZIP containing only refused Parquet files can complete with zero uploads. Report the uploaded count and the warnings together, and do not describe completion alone as a complete import.
