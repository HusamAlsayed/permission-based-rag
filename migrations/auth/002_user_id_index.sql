-- Profiles are read and changed by the user id in the access token.
CREATE UNIQUE INDEX IF NOT EXISTS auth_users_user_id_key ON auth_users (user_id);
