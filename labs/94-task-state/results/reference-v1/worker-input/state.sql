-- Application authority only. Never ATTACH tool.sqlite3.
CREATE TABLE tasks (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  binding_json BLOB NOT NULL,
  binding_sha256 TEXT NOT NULL CHECK(length(binding_sha256)=64),
  last_event_seq INTEGER NOT NULL CHECK(last_event_seq>=1),
  state_json BLOB NOT NULL,
  state_sha256 TEXT NOT NULL CHECK(length(state_sha256)=64),
  PRIMARY KEY(owner_id, task_id)
);
CREATE TABLE events (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  seq INTEGER NOT NULL CHECK(seq>=1),
  kind TEXT NOT NULL,
  event_json BLOB NOT NULL,
  event_sha256 TEXT NOT NULL CHECK(length(event_sha256)=64),
  PRIMARY KEY(owner_id, task_id, seq),
  FOREIGN KEY(owner_id, task_id) REFERENCES tasks(owner_id, task_id)
);
CREATE TABLE proposals (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  proposal_index INTEGER NOT NULL CHECK(proposal_index>=0),
  raw_bytes BLOB NOT NULL,
  raw_sha256 TEXT NOT NULL CHECK(length(raw_sha256)=64),
  kind TEXT NOT NULL CHECK(kind IN ('save_card','final')),
  operation_id TEXT NOT NULL,
  PRIMARY KEY(owner_id, task_id, proposal_index),
  FOREIGN KEY(owner_id, task_id) REFERENCES tasks(owner_id, task_id)
);
CREATE TABLE operations (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  operation_id TEXT NOT NULL,
  request_json BLOB NOT NULL,
  request_sha256 TEXT NOT NULL CHECK(length(request_sha256)=64),
  PRIMARY KEY(owner_id, task_id, operation_id),
  UNIQUE(owner_id, task_id),
  FOREIGN KEY(owner_id, task_id) REFERENCES tasks(owner_id, task_id)
);
CREATE TABLE accepted_receipts (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  operation_id TEXT NOT NULL,
  receipt_json BLOB NOT NULL,
  receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
  PRIMARY KEY(owner_id, task_id, operation_id),
  FOREIGN KEY(owner_id, task_id, operation_id)
    REFERENCES operations(owner_id, task_id, operation_id)
);
