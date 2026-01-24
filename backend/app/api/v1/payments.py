"""Payment/subscription endpoints."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession

router = APIRouter()


@router.get("/subscription")
async def get_subscription(current_user: CurrentUser, db: DbSession) -> dict:
    """Get current subscription status."""
    # TODO: Implement subscription retrieval
    return {
        "plan": "free",
        "status": "active",
        "features": ["basic_interviews", "limited_feedback"],
    }


@router.post("/checkout")
async def create_checkout_session(
    plan: str,
    current_user: CurrentUser,
    db: DbSession,
) -> dict:
    """Create Stripe checkout session."""
    # TODO: Implement Stripe integration
    return {"checkout_url": "https://checkout.stripe.com/placeholder"}


@router.post("/webhook")
async def stripe_webhook() -> dict:
    """Handle Stripe webhooks."""
    # TODO: Implement webhook handling
    return {"received": True}
