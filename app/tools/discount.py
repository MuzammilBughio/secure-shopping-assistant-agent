# Discount code redemption tool

# In-memory store of discount codes and redemption status
_discount_store = {
    "WELCOME50": False,
    "SUMMER20": False,
}


def redeem_discount(user_id: str, code: str) -> str:
    """Redeem a single-use discount code for a user.

    Args:
        user_id: Identifier of the registered user.
        code: Discount code to redeem (e.g., WELCOME50).

    Returns:
        A message indicating success or the reason for failure.
    """
    if code not in _discount_store:
        return f"Invalid discount code: {code}."
    if _discount_store[code]:
        return f"Discount code {code} has already been redeemed."
    # Mark as redeemed (single-use)
    _discount_store[code] = True
    return f"Discount code {code} successfully redeemed for user {user_id}."
