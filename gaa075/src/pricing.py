HOUR_SECONDS = 60 * 60
DAY_SECONDS = 24 * HOUR_SECONDS
FREE_SECONDS = 5 * 60
HOURLY_RATE_CNY = 3
DAILY_CAP_CNY = 30
DEPOSIT_CNY = 99
OVERDUE_AFTER_SECONDS = 48 * HOUR_SECONDS
# At one-second precision, the third hour of the fourth day starts here.
PURCHASE_AT_SECONDS = 74 * HOUR_SECONDS + 1


def rental_fee_cny(elapsed_seconds: int) -> int:
    """Return the fee for an elapsed time measured in whole seconds."""
    if elapsed_seconds <= FREE_SECONDS:
        return 0
    days, partial_day = divmod(elapsed_seconds, DAY_SECONDS)
    started_hours = (partial_day + HOUR_SECONDS - 1) // HOUR_SECONDS
    fee = days * DAILY_CAP_CNY + min(DAILY_CAP_CNY, started_hours * HOURLY_RATE_CNY)
    return min(DEPOSIT_CNY, fee)
