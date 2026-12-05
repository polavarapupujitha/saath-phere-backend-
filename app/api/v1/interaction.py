"""Search, Interests, Matches & Shortlists APIs (§6A.2, §6A.3)"""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.dependencies import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.interaction import (
    InterestCreate, 
    SavedSearchCreate, 
    ShortlistCreate
)
from app.supabase_client import supabase_admin

router = APIRouter(tags=["interactions"])

# ==========================================
# SEARCH API
# ==========================================
@router.get("/search", response_model=SuccessResponse)
async def search_profiles(
    religion: str = None, 
    gender: str = None, 
    min_age: int = None,
    user: dict = Depends(get_current_user)
):
    """
    Search profiles based on filters. 
    """
    query = supabase_admin.table("profiles").select("*, users(email)")
    
    if religion:
        query = query.eq("religion", religion)
    if gender:
        query = query.eq("gender", gender)
    
    try:
        res = query.execute()
        return SuccessResponse(data=res.data, message="Search results fetched")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

# ==========================================
# SAVED SEARCHES APIs
# ==========================================
@router.post("/search/save", response_model=SuccessResponse)
async def save_search(payload: SavedSearchCreate, user: dict = Depends(get_current_user)):
    """Save a search filter for future use"""
    user_id = user.get("sub")
    
    data = {
        "user_id": user_id,
        "search_name": payload.search_name,
        "filters": payload.filters
    }
    
    try:
        res = supabase_admin.table("saved_searches").insert(data).execute()
        return SuccessResponse(data=res.data[0], message="Search saved successfully")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save search: {str(e)}")

@router.get("/search/saved", response_model=SuccessResponse)
async def get_saved_searches(user: dict = Depends(get_current_user)):
    """Get all saved searches for the user"""
    user_id = user.get("sub")
    try:
        res = supabase_admin.table("saved_searches").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
        return SuccessResponse(data=res.data, message="Saved searches fetched")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch saved searches: {str(e)}")

# ==========================================
# INTERESTS APIs
# ==========================================
@router.post("/interests/send", response_model=SuccessResponse)
async def send_interest(payload: InterestCreate, user: dict = Depends(get_current_user)):
    sender_id = user.get("sub")
    
    if str(payload.receiver_id) == sender_id:
        raise HTTPException(status_code=400, detail="Cannot send interest to yourself")

    data = {
        "sender_id": sender_id,
        "receiver_id": str(payload.receiver_id),
        "status": "pending"
    }
    
    try:
        res = supabase_admin.table("interests").insert(data).execute()
        return SuccessResponse(data=res.data[0], message="Interest sent successfully")
    except Exception as e:
        if "duplicate" in str(e).lower():
            raise HTTPException(status_code=400, detail="Interest already sent")
        raise HTTPException(status_code=500, detail=f"Failed to send interest: {str(e)}")

@router.get("/interests/received", response_model=SuccessResponse)
async def received_interests(user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    try:
        res = supabase_admin.table("interests").select("*, sender:users!sender_id(email), sender_profile:profiles!sender_id(*)").eq("receiver_id", user_id).eq("status", "pending").execute()
        return SuccessResponse(data=res.data, message="Received interests fetched")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch received interests: {str(e)}")

@router.put("/interests/{interest_id}/accept", response_model=SuccessResponse)
async def accept_interest(interest_id: str, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    
    try:
        interest = supabase_admin.table("interests").select("*").eq("id", interest_id).eq("receiver_id", user_id).execute().data
        if not interest:
            raise HTTPException(status_code=404, detail="Interest not found")
            
        supabase_admin.table("interests").update({"status": "accepted"}).eq("id", interest_id).execute()
        
        sender_id = interest[0]["sender_id"]
        u1, u2 = sorted([user_id, sender_id])
        
        existing_match = supabase_admin.table("matches").select("*").eq("user1_id", u1).eq("user2_id", u2).execute().data
        if not existing_match:
            supabase_admin.table("matches").insert({"user1_id": u1, "user2_id": u2}).execute()

        return SuccessResponse(data={}, message="Interest accepted and Match created!")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to accept interest: {str(e)}")

@router.get("/matches", response_model=SuccessResponse)
async def get_matches(user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    try:
        res = supabase_admin.table("matches").select("*").or_(f"user1_id.eq.{user_id},user2_id.eq.{user_id}").execute()
        return SuccessResponse(data=res.data, message="Matches fetched")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch matches: {str(e)}")

# ==========================================
# SHORTLISTS APIs
# ==========================================
@router.post("/shortlists", response_model=SuccessResponse)
async def add_to_shortlist(payload: ShortlistCreate, user: dict = Depends(get_current_user)):
    """Add a profile to shortlist"""
    user_id = user.get("sub")
    
    if str(payload.target_user_id) == user_id:
        raise HTTPException(status_code=400, detail="Cannot shortlist yourself")

    data = {
        "user_id": user_id,
        "target_user_id": str(payload.target_user_id)
    }
    
    try:
        res = supabase_admin.table("shortlists").insert(data).execute()
        return SuccessResponse(data=res.data[0], message="Profile shortlisted")
    except Exception as e:
        if "duplicate" in str(e).lower():
            raise HTTPException(status_code=400, detail="Profile already in shortlist")
        raise HTTPException(status_code=500, detail=f"Failed to shortlist: {str(e)}")

@router.get("/shortlists", response_model=SuccessResponse)
async def get_shortlists(user: dict = Depends(get_current_user)):
    """Get all shortlisted profiles"""
    user_id = user.get("sub")
    try:
        # Supabase lo join cheyadam (profiles table tho)
        res = supabase_admin.table("shortlists").select("*, target_profile:profiles!target_user_id(*)").eq("user_id", user_id).execute()
        return SuccessResponse(data=res.data, message="Shortlists fetched")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch shortlists: {str(e)}")

@router.delete("/shortlists/{shortlist_id}", response_model=SuccessResponse)
async def remove_from_shortlist(shortlist_id: str, user: dict = Depends(get_current_user)):
    """Remove a profile from shortlist"""
    user_id = user.get("sub")
    try:
        res = supabase_admin.table("shortlists").delete().eq("id", shortlist_id).eq("user_id", user_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Shortlist entry not found")
        return SuccessResponse(data={}, message="Removed from shortlist")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove shortlist: {str(e)}")