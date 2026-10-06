-- Local teaching backend. Each artifact + durable receipt uses one transaction.
CREATE TABLE artifacts (
  artifact_id TEXT PRIMARY KEY NOT NULL,
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  operation_id TEXT NOT NULL,
  content_bytes BLOB NOT NULL,
  content_sha256 TEXT NOT NULL CHECK(length(content_sha256)=64)
);
CREATE INDEX artifact_scope ON artifacts(owner_id, task_id, operation_id);
CREATE TABLE receipts (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  operation_id TEXT NOT NULL,
  request_sha256 TEXT NOT NULL CHECK(length(request_sha256)=64),
  artifact_id TEXT NOT NULL,
  receipt_json BLOB NOT NULL,
  receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
  PRIMARY KEY(owner_id, task_id, operation_id),
  FOREIGN KEY(artifact_id) REFERENCES artifacts(artifact_id)
);
