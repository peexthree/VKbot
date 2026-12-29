from .core import UserStorageError, init_db, close_db, get_user, get_user_by_tg, get_user_by_account_id, get_all_users, get_user_by_cipher, call_rpc
from .users import (
    create_user, create_tg_user, update_user, update_tg_user, update_user_by_account_id,
    delete_user, delete_tg_user, delete_user_by_account_id, delete_user_record,
    get_user_last_activity, is_user_inactive, is_user_protected_from_cleanup, is_junk_account,
    find_inactive_users_for_cleanup, cleanup_inactive_users,
    get_user_count, get_users_paginated,
    add_energy, spend_user_balance, add_energy_by_account, spend_user_balance_by_account,
    link_tg_to_vk_account, get_new_tg_users_since,
)
from .states import get_user_state, set_user_state, check_and_save_transaction
from .events import add_event, is_first_payment, get_recent_events, count_events_since
from .payments import is_payment_processed, mark_payment_as_processed, unmark_payment_as_processed, credit_payment_atomic
from .feedbacks import save_feedback, get_last_feedbacks, get_unposted_feedbacks, mark_feedbacks_as_posted

__all__ = [
    "UserStorageError",
    "init_db", "close_db", "get_user", "get_user_by_tg", "get_user_by_account_id",
    "get_all_users", "get_user_by_cipher", "call_rpc",
    "create_user", "create_tg_user", "update_user", "update_tg_user", "update_user_by_account_id",
    "delete_user", "delete_tg_user", "delete_user_by_account_id", "delete_user_record",
    "get_user_last_activity", "is_user_inactive", "is_user_protected_from_cleanup", "is_junk_account",
    "find_inactive_users_for_cleanup", "cleanup_inactive_users",
    "get_user_count",
    "get_user_state", "set_user_state", "check_and_save_transaction",
    "add_event", "is_first_payment", "get_recent_events", "count_events_since",
    "get_users_paginated",
    "add_energy", "spend_user_balance", "add_energy_by_account", "spend_user_balance_by_account",
    "link_tg_to_vk_account", "get_new_tg_users_since",
    "is_payment_processed", "mark_payment_as_processed", "unmark_payment_as_processed", "credit_payment_atomic",
    "save_feedback", "get_last_feedbacks", "get_unposted_feedbacks", "mark_feedbacks_as_posted"
]
