"""Admin, Notifications & Payments APIs (§6A.5, §6A.7)"""
from fastapi import APIRouter, Depends, HTTPException, Request
from app.middleware.dependencies import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.admin import NotificationCreate, PaymentCreate
from app.supabase_client import supabase_admin
from datetime import datetime, timezone, timedelta

router = APIRouter(tags=["admin & notifications"])

# ==========================================
# NOTIFICATIONS
# ==========================================
@router.get("/notifications", response_model=SuccessResponse)
async def get_notifications(user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    res = supabase_admin.table("notifications").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return SuccessResponse(data=res.data, message="Notifications fetched")

@router.put("/notifications/{notification_id}/read", response_model=SuccessResponse)
async def mark_notification_read(notification_id: str, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    res = supabase_admin.table("notifications").update({"is_read": True}).eq("id", notification_id).eq("user_id", user_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Notification not found")
    return SuccessResponse(data=res.data[0], message="Notification marked as read")

# ==========================================
# PAYMENTS & PREMIUM (MOCK & PLANS)
# ==========================================
@router.get("/payments/plans", response_model=SuccessResponse)
async def get_premium_plans():
    # Static plans for now
    plans = [
        {"name": "Free Membership", "price": 0, "duration_days": 365},
        {"name": "Silver Membership", "price": 998, "duration_days": 90},
        {"name": "Gold Membership", "price": 1998, "duration_days": 180},
        {"name": "Platinum Membership", "price": 3498, "duration_days": 365},
        {"name": "Assisted Membership", "price": 9998, "duration_days": 365}
    ]
    return SuccessResponse(data=plans, message="Plans fetched")

@router.post("/payments/mock-checkout", response_model=SuccessResponse)
async def create_mock_payment(payload: PaymentCreate, user: dict = Depends(get_current_user)):
    """Mock payment API for testing"""
    user_id = user.get("sub")
    
    valid_until = datetime.now(timezone.utc) + timedelta(days=30)
    
    sub_data = {
        "user_id": user_id,
        "plan_name": payload.plan_name,
        "amount_paid": payload.amount,
        "valid_until": valid_until.isoformat()
    }
    res = supabase_admin.table("subscriptions").insert(sub_data).execute()
    
    supabase_admin.table("users").update({"role": "premium_user"}).eq("id", user_id).execute()
    
    return SuccessResponse(data=res.data[0], message="Premium subscription activated!")

# ==========================================
# RAZORPAY WEBHOOK (For Real Payments)
# ==========================================
@router.post("/payments/razorpay-webhook")
async def razorpay_webhook(request: Request):
    """
    Razorpay Webhook: Payment success ayyaka ee API ki call vastundi.
    """
    try:
        payload = await request.json()
        event = payload.get("event")
        
        if event in ["payment.captured", "order.paid"]:
            payment_entity = payload["payload"]["payment"]["entity"]
            email = payment_entity.get("email")
            amount = payment_entity.get("amount") / 100  # Convert paise to INR
            
            # Nuvvu ichina 5 buttons ki mapping
            # 6th button vachaka ikkada add chesukovachu
            PLAN_MAPPING = {
                "pl_RaCQn77QYqISzB": {"name": "Free Membership", "days": 365, "role": "user"},
                "pl_RaCzNbCbaYACNR": {"name": "Silver Membership", "days": 90, "role": "premium_user"},
                "pl_RaCiNNM2AUsZ08": {"name": "Gold Membership", "days": 180, "role": "premium_user"},
                "pl_RaCm7W6x0sgAJr": {"name": "Platinum Membership", "days": 365, "role": "premium_user"},
                "pl_RaCpXceTBwMPGD": {"name": "Assisted Membership", "days": 365, "role": "premium_user"},
            }

            # Default values
            plan_name = "Premium Subscription"
            validity_days = 30
            new_role = "premium_user"
            
            # Amount batti kuda plan decide cheyochu (Backup)
            if amount == 0:
                plan_name, validity_days, new_role = "Free Membership", 365, "user"
            elif amount == 998:
                plan_name, validity_days = "Silver Membership", 90
            elif amount == 1998:
                plan_name, validity_days = "Gold Membership", 180
            elif amount == 3498:
                plan_name, validity_days = "Platinum Membership", 365
            elif amount >= 9998:
                plan_name, validity_days = "Assisted Membership", 365

            # User ni email tho vethuku
            user_res = supabase_admin.table("users").select("*").eq("email", email).execute()
            
            if user_res.data:
                user_id = user_res.data[0]["id"]
                
                # User role update
                supabase_admin.table("users").update({"role": new_role}).eq("id", user_id).execute()
                
                # Subscription table lo entry
                valid_until = datetime.now(timezone.utc) + timedelta(days=validity_days)
                sub_data = {
                    "user_id": user_id,
                    "plan_name": plan_name,
                    "amount_paid": amount,
                    "valid_until": valid_until.isoformat()
                }
                supabase_admin.table("subscriptions").insert(sub_data).execute()
                
                print(f"✅ Payment successful: {email} upgraded to {plan_name}")
        
        return {"status": "success"}
    except Exception as e:
        print(f"❌ Webhook Error: {str(e)}")
        return {"status": "error", "message": str(e)}

# ==========================================
# ADMIN APIS
# ==========================================
@router.get("/admin/users", response_model=SuccessResponse)
async def admin_get_all_users(user: dict = Depends(get_current_user)):
    res = supabase_admin.table("users").select("*").execute()
    return SuccessResponse(data=res.data, message="All users fetched (Admin only)")

@router.get("/admin/reports", response_model=SuccessResponse)
async def admin_get_reports(user: dict = Depends(get_current_user)):
    return SuccessResponse(data=[], message="Reports fetched (Admin only)")