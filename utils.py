"""Backward-compatible facade re-exporting modular helpers from services/."""

from services.db_helpers import (  # noqa: F401
    execute_transaction,
    execute_query,
    fetch_one,
    fetch_all,
)
from services.auth_service import (  # noqa: F401
    TRIAL_DAYS,
    is_password_hashed,
    hash_password,
    verify_password,
    get_install_date,
    set_install_date_if_not_exists,
    is_trial_expired,
    get_remaining_trial_days,
)
from services.billing_service import (  # noqa: F401
    get_customer_bills,
    get_last_bill,
    create_bill,
    update_bill,
    record_payment,
    get_bill_balance,
    save_draft,
    get_all_drafts,
    get_draft_details,
    delete_draft,
    get_recent_transactions,
)
from services.inventory_service import (  # noqa: F401
    create_purchase,
    update_purchase,
    sync_all_inventory,
    get_product_stock,
    update_product_stock,
    get_single_product,
    search_products,
    adjust_stock,
    get_stock_movements,
    get_stock_alerts,
)
from services.erp_service import (  # noqa: F401
    get_dashboard_stats,
    add_expense,
    get_expenses,
    delete_expense,
    get_profit_loss_summary,
    get_gstr1_report,
    get_gstr2_report,
    get_gstr3b_summary,
)
from services.ui_helpers import (  # noqa: F401
    format_currency,
    resource_path,
    center_toplevel_window,
    show_auto_closing_messagebox,
)
