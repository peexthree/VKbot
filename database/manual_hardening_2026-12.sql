-- =====================================================================
-- АНТИ-ТАР: ручной hardening для Supabase (аудит 2026-12, спринт P1-2)
-- =====================================================================
-- Запуск: Supabase Dashboard -> SQL Editor, ПОЭТАПНО, шаг за шагом.
-- НЕ запускать одним махом до проверки шага 0.
--
-- ШАГ 0 (ОБЯЗАТЕЛЬНО ДО SQL):
--   В Render env ОБОИХ сервисов (vkbot и anti-taro-tg) должен стоять
--   SUPABASE_SERVICE_KEY - бот ходит в Supabase с ним (database/config.py),
--   и VK_SECRET_KEY / TG_WEBHOOK_SECRET непустые (fail-closed в коде).
--   Проверка шага 0: оба бота после деплоя работают, баланс начисляется.
--   Если SUPABASE_SERVICE_KEY не задан - СТОП: отзовёте доступ боту.
--
-- ШАГ 1: атомарное зачисление платежей (новая RPC спринта P1-2).
--   Без неё код уходит в легаси-путь и работает, но дубль при ретрае
--   провайдера возможен. Применять вместе с остальными шагами.
-- ШАГ 2: REVOKE anon/authenticated на балансные RPC (только service_role).
-- ШАГ 3: DROP exec_sql (произвольный SQL через RPC - не нужен, кнопка
--   SQL-консоли удалена из админки ещё в 2026-11).
-- ШАГ 4 (Phase B): закрыть anon-чтение всех профилей и включить RLS
--   на таблицах без политик. Публичные политики community_posts/feedbacks
--   не трогаем - их читает мобильный клиент.
-- ШАГ 5: проверочные запросы внизу файла + Security Advisor.
--
-- ВАЖНО про мобильный клиент: sync_mobile_progress намеренно оставлен
-- доступен anon (мобилка ходит напрямую с капами 3000 кликов/сутки).
-- Привязать его к auth.uid() - отдельный спринт, в этот файл не входит.
-- =====================================================================


-- ---------------------------------------------------------------------
-- ШАГ 1: credit_payment_atomic - claim платежа + начисление одной
-- транзакцией на единый account_id. Дубликат платежа -> строка
-- already_processed=true, энергия второй раз не начисляется.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION credit_payment_atomic(p_payment_id TEXT, p_account_id UUID, p_amount INTEGER)
RETURNS TABLE(success BOOLEAN, already_processed BOOLEAN, new_balance INTEGER)
LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
    v_inserted INTEGER;
    v_balance INTEGER;
BEGIN
    IF p_amount IS NULL OR p_amount <= 0 THEN
        RAISE EXCEPTION 'credit_payment_atomic: amount must be positive';
    END IF;

    INSERT INTO processed_payments (payment_id)
    VALUES (p_payment_id)
    ON CONFLICT (payment_id) DO NOTHING;
    GET DIAGNOSTICS v_inserted = ROW_COUNT;

    IF v_inserted = 0 THEN
        RETURN QUERY SELECT FALSE, TRUE, NULL::INTEGER;
        RETURN;
    END IF;

    UPDATE vk_esoteric_users
    SET balance = COALESCE(balance, 0) + p_amount
    WHERE account_id = p_account_id
    RETURNING balance INTO v_balance;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'credit_payment_atomic: account % not found', p_account_id;
    END IF;

    RETURN QUERY SELECT TRUE, FALSE, v_balance;
END;
$$;


-- ---------------------------------------------------------------------
-- ШАГ 2: балансные и промо RPC - только service_role.
-- Anon-ключ публичен (мобилка, Mini App, виден в клиентском коде):
-- доступ anon к increment/spend = печать и слив энергии любому.
-- ---------------------------------------------------------------------
REVOKE ALL ON FUNCTION increment_user_balance(BIGINT, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION increment_user_balance(BIGINT, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION increment_user_balance(BIGINT, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION increment_user_balance(BIGINT, INTEGER) TO service_role;

REVOKE ALL ON FUNCTION spend_user_balance(BIGINT, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION spend_user_balance(BIGINT, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION spend_user_balance(BIGINT, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION spend_user_balance(BIGINT, INTEGER) TO service_role;

REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION increment_user_balance_by_account(UUID, INTEGER) TO service_role;

REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION spend_user_balance_by_account(UUID, INTEGER) TO service_role;

REVOKE ALL ON FUNCTION activate_hidden_promo(BIGINT, TEXT) FROM PUBLIC;
REVOKE ALL ON FUNCTION activate_hidden_promo(BIGINT, TEXT) FROM anon;
REVOKE ALL ON FUNCTION activate_hidden_promo(BIGINT, TEXT) FROM authenticated;
GRANT EXECUTE ON FUNCTION activate_hidden_promo(BIGINT, TEXT) TO service_role;

REVOKE ALL ON FUNCTION credit_payment_atomic(TEXT, UUID, INTEGER) FROM PUBLIC;
REVOKE ALL ON FUNCTION credit_payment_atomic(TEXT, UUID, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION credit_payment_atomic(TEXT, UUID, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION credit_payment_atomic(TEXT, UUID, INTEGER) TO service_role;

REVOKE ALL ON FUNCTION secure_modify_balance(BIGINT, INTEGER, TEXT) FROM PUBLIC;
REVOKE ALL ON FUNCTION secure_modify_balance(BIGINT, INTEGER) FROM anon;
REVOKE ALL ON FUNCTION secure_modify_balance(BIGINT, INTEGER) FROM authenticated;
GRANT EXECUTE ON FUNCTION secure_modify_balance(BIGINT, INTEGER) TO service_role;


-- ---------------------------------------------------------------------
-- ШАГ 3: exec_sql - произвольный SQL с правами владельца функции.
-- После DROP старая памятка database/admin_tools.sql опасна: не
-- запускать её, она пересоздаёт exec_sql без revoke.
-- ---------------------------------------------------------------------
DROP FUNCTION IF EXISTS exec_sql(text);


-- ---------------------------------------------------------------------
-- ШАГ 4 (Phase B): RLS везде, anon по умолчанию ничего не читает.
-- service_role обходит RLS - бот продолжит работать.
-- Политику USING(true) на профилях сносим целиком: чтения профилей
-- анонимом не было никогда, мобилка ходит через RPC.
-- ---------------------------------------------------------------------
DROP POLICY IF EXISTS "Users can read own profile" ON vk_esoteric_users;

ALTER TABLE vk_esoteric_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_clicks ENABLE ROW LEVEL SECURITY;
ALTER TABLE active_polls ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_daily_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE processed_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE hidden_promos ENABLE ROW LEVEL SECURITY;
ALTER TABLE promo_activations ENABLE ROW LEVEL SECURITY;
-- feedbacks / community_posts / mobile_user_progress: RLS уже включён
-- в database_sync.sql, публичные SELECT-политики feedbacks и
-- community_posts сохранены намеренно (читает мобильный клиент).


-- ---------------------------------------------------------------------
-- ШАГ 5: ПРОВЕРКА (запускать SELECT-ы ниже после шагов 1-4)
-- ---------------------------------------------------------------------
-- 5.1 Балансные RPC недоступны anon/authenticated (должно быть пусто
--     по anon/authenticated, только service_role):
-- SELECT routine_name, grantee, privilege_type
-- FROM information_schema.routine_privileges
-- WHERE routine_name IN (
--   'increment_user_balance', 'spend_user_balance',
--   'increment_user_balance_by_account', 'spend_user_balance_by_account',
--   'activate_hidden_promo', 'credit_payment_atomic', 'secure_modify_balance')
-- ORDER BY routine_name, grantee;
--
-- 5.2 exec_sql отсутствует (должно быть пусто):
-- SELECT proname FROM pg_proc WHERE proname = 'exec_sql';
--
-- 5.3 RLS включена на всех таблицах бота (relrowsecurity = true):
-- SELECT relname, relrowsecurity FROM pg_class
-- WHERE relname IN ('vk_esoteric_users','events','post_history','post_clicks',
--   'active_polls','post_daily_log','processed_payments','hidden_promos',
--   'promo_activations','feedbacks','community_posts','mobile_user_progress')
-- ORDER BY relname;
--
-- 5.4 Атомарность на живом платеже: повторный вызов с тем же payment_id
--     должен вернуть already_processed=true и не изменить баланс:
-- SELECT * FROM credit_payment_atomic('manual_check_2026_12', '<account_id>', 1);
-- SELECT * FROM credit_payment_atomic('manual_check_2026_12', '<account_id>', 1);
-- DELETE FROM processed_payments WHERE payment_id = 'manual_check_2026_12';
--
-- 5.5 Anon-ключом из браузера/curl: GET /rest/v1/vk_esoteric_users должен
--     дать 401/403 или пустой список, POST /rest/v1/rpc/increment_user_balance
--     должен дать 401/403. Если читает профили - шаг 4 не применился.
--
-- 5.6 Supabase Dashboard -> Security Advisor: критичных замечаний по RLS нет.
--
-- 5.7 После SQL: купить что-нибудь в VK и TG ботах, проверить баланс
--     и оплату энергии в обоих - бот ходит только service_role.
-- ---------------------------------------------------------------------
