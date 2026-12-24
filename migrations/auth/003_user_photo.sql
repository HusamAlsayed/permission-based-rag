-- On the account rather than keyed by user id, which changes when a password is reset.
ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS photo BYTEA;
