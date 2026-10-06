-- Future live-model adapter only: separate requests.sqlite3 authority.
-- The default authored runner must not create/use this DB or load a model.
CREATE TABLE model_requests (
  owner_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  proposal_index INTEGER NOT NULL CHECK(proposal_index>=0 AND proposal_index<8),
  request_id TEXT NOT NULL UNIQUE,
  input_identity_sha256 TEXT NOT NULL CHECK(length(input_identity_sha256)=64),
  messages_bytes BLOB NOT NULL,
  messages_sha256 TEXT NOT NULL CHECK(length(messages_sha256)=64),
  rendered_prompt_bytes BLOB NOT NULL,
  input_ids_json BLOB NOT NULL,
  reserved_new_tokens INTEGER NOT NULL CHECK(reserved_new_tokens>=1 AND reserved_new_tokens<=512),
  state TEXT NOT NULL CHECK(state IN ('reserved','response_saved','unknown','error')),
  response_bytes BLOB,
  response_sha256 TEXT,
  new_ids_json BLOB,
  generated_tokens INTEGER CHECK(generated_tokens>=0 AND generated_tokens<=512),
  finish_reason TEXT,
  error_json BLOB,
  PRIMARY KEY(owner_id, task_id, proposal_index),
  CHECK (
    (state='response_saved' AND response_bytes IS NOT NULL AND response_sha256 IS NOT NULL
     AND new_ids_json IS NOT NULL AND generated_tokens IS NOT NULL AND finish_reason IS NOT NULL)
    OR (state IN ('reserved','unknown','error') AND response_bytes IS NULL
        AND response_sha256 IS NULL AND new_ids_json IS NULL AND generated_tokens IS NULL)
  )
);
