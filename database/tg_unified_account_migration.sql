-- =====================================================================
-- Unified Account Migration (VK + Telegram) for АНТИ-ТАР
-- Safe, idempotent migration for Supabase SQL Editor.
-- Preserves 100% backward compatibility with existing VK bot queries & RPCs.
-- =====================================================================

-- 1. Add internal surrogate primary key `account_id` and Telegram fields
ALTER TABLE vk_esoteric_users
    ADD COLUMN IF NOT EXISTS account_id UUID DEFAULT gen_random_uuid();

UPDATE vk_esoteric_users
SET account_id = gen_random_uuid()
WHERE account_id IS NULL;

ALTER TABLE vk_esoteric_users
    ALTER COLUMN account_id SET NOT NULL;

ALTER TABLE vk_esoteric_users
    ADD COLUMN IF NOT EXISTS tg_id BIGINT;

ALTER TABLE vk_esoteric_users
    ADD COLUMN IF NOT EXISTS tg_username TEXT DEFAULT '';

ALTER TABLE vk_esoteric_users
    ADD COLUMN IF NOT EXISTS primary_platform TEXT DEFAULT 'vk';

-- 2. Switch PRIMARY KEY from `vk_id` to `account_id` so Telegram-only users
--    can exist with vk_id = NULL, while keeping vk_id & tg_id unique.
DO $$
DECLARE
    pk_name TEXT;
    pk_cols TEXT;
BEGIN
    SELECT c.conname, string_agg(a.attname, ',' ORDER BY k.ord)
    INTO pk_name, pk_cols
    FROM pg_constraint c
    JOIN pg_class t ON t.oid = c.conrelid
    JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord) ON true
    JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
    WHERE t.relname = 'vk_esoteric_users' AND c.contype = 'p'
    GROUP BY c.conname;

    IF pk_name IS NOT NULL AND pk_cols <> 'account_id' THEN
        EXECUTE format('ALTER TABLE vk_esoteric_users DROP CONSTRAINT %I', pk_name);
        ALTER TABLE vk_esoteric_users ADD CONSTRAINT vk_esoteric_users_pkey PRIMARY KEY (account_id);
    ELSIF pk_name IS NULL THEN
        ALTER TABLE vk_esoteric_users ADD CONSTRAINT vk_esoteric_users_pkey PRIMARY KEY (account_id);
    END IF;
END $$;

ALTER TABLE vk_esoteric_users
    ALTER COLUMN vk_id DROP NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vk_esoteric_users_vk_id
    ON vk_esoteric_users (vk_id)
    WHERE vk_id IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_vk_esoteric_users_tg_id
    ON vk_esoteric_users (tg_id)
    WHERE tg_id IS NOT NULL;

-- 3. Platform-agnostic balance RPCs by `account_id`
CREATE OR REPLACE FUNCTION increment_user_balance_by_account(p_account_id UUID, p_amount INTEGER)
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    new_balance INTEGER;
BEGIN
    UPDATE vk_esoteric_users
    SET balance = COALESCE(balance, 0) + p_amount
    WHERE account_id = p_account_id
    RETURNING balance INTO new_balance;

    RETURN new_balance;
END;
$$;

CREATE OR REPLACE FUNCTION spend_user_balance_by_account(p_account_id UUID, p_amount INTEGER)
RETURNS TABLE(success BOOLEAN, new_balance INTEGER)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_balance INTEGER;
BEGIN
    IF p_amount < 0 THEN
        RETURN QUERY SELECT FALSE, NULL::INTEGER;
        RETURN;
    END IF;

    UPDATE vk_esoteric_users
    SET balance = balance - p_amount
    WHERE account_id = p_account_id
      AND COALESCE(balance, 0) >= p_amount
    RETURNING balance INTO v_balance;

    IF FOUND THEN
        RETURN QUERY SELECT TRUE, v_balance;
    ELSE
        SELECT COALESCE(balance, 0) INTO v_balance
        FROM vk_esoteric_users
        WHERE account_id = p_account_id;
        RETURN QUERY SELECT FALSE, COALESCE(v_balance, 0);
    END IF;
END;
$$;

-- Аудит 2026-12: балансные RPC только service_role (см. database_sync.sql).
REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) TO service_role;
REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) TO service_role;
