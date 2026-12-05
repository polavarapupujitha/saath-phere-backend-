"""Profile APIs — Create, Read, Update user details (§6A.1)"""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.dependencies import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.profile import (
    ProfileBase, FamilyDetailsBase, EducationCareerBase,
    HoroscopeBase, PartnerPreferencesBase, PhotoUploadRequest,
    LinkParentRequest
)
from app.supabase_client import supabase_admin
import uuid

router = APIRouter(prefix="/profiles", tags=["profiles"])

# ==========================================
# GET PROFILE
# ==========================================
@router.get("/me", response_model=SuccessResponse)
async def get_my_profile(user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    profile = supabase_admin.table("profiles").select("*").eq("user_id", user_id).execute().data
    family = supabase_admin.table("family_details").select("*").eq("user_id", user_id).execute().data
    education = supabase_admin.table("education_career").select("*").eq("user_id", user_id).execute().data
    horoscope = supabase_admin.table("horoscope").select("*").eq("user_id", user_id).execute().data
    prefs = supabase_admin.table("partner_preferences").select("*").eq("user_id", user_id).execute().data
    
    return SuccessResponse(
        data={
            "profile": profile[0] if profile else {},
            "family": family[0] if family else {},
            "education": education[0] if education else {},
            "horoscope": horoscope[0] if horoscope else {},
            "preferences": prefs[0] if prefs else {},
        },
        message="Profile fetched successfully"
    )

# ==========================================
# UPDATE PROFILE SECTIONS
# ==========================================
@router.put("/me/basic", response_model=SuccessResponse)
async def update_basic_profile(payload: ProfileBase, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    data = payload.model_dump(exclude_unset=True)
    
    existing = supabase_admin.table("profiles").select("id").eq("user_id", user_id).execute().data
    if existing:
        supabase_admin.table("profiles").update(data).eq("user_id", user_id).execute()
    else:
        data["user_id"] = user_id
        supabase_admin.table("profiles").insert(data).execute()
        
    return SuccessResponse(data=data, message="Basic profile updated")

@router.put("/me/family", response_model=SuccessResponse)
async def update_family(payload: FamilyDetailsBase, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    data = payload.model_dump(exclude_unset=True)
    
    existing = supabase_admin.table("family_details").select("id").eq("user_id", user_id).execute().data
    if existing:
        supabase_admin.table("family_details").update(data).eq("user_id", user_id).execute()
    else:
        data["user_id"] = user_id
        supabase_admin.table("family_details").insert(data).execute()
        
    return SuccessResponse(data=data, message="Family details updated")

@router.put("/me/education", response_model=SuccessResponse)
async def update_education(payload: EducationCareerBase, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    data = payload.model_dump(exclude_unset=True)
    existing = supabase_admin.table("education_career").select("id").eq("user_id", user_id).execute().data
    if existing:
        supabase_admin.table("education_career").update(data).eq("user_id", user_id).execute()
    else:
        data["user_id"] = user_id
        supabase_admin.table("education_career").insert(data).execute()
    return SuccessResponse(data=data, message="Education details updated")

@router.put("/me/horoscope", response_model=SuccessResponse)
async def update_horoscope(payload: HoroscopeBase, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    data = payload.model_dump(exclude_unset=True)
    existing = supabase_admin.table("horoscope").select("id").eq("user_id", user_id).execute().data
    if existing:
        supabase_admin.table("horoscope").update(data).eq("user_id", user_id).execute()
    else:
        data["user_id"] = user_id
        supabase_admin.table("horoscope").insert(data).execute()
    return SuccessResponse(data=data, message="Horoscope details updated")

@router.put("/me/preferences", response_model=SuccessResponse)
async def update_preferences(payload: PartnerPreferencesBase, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    data = payload.model_dump(exclude_unset=True)
    existing = supabase_admin.table("partner_preferences").select("id").eq("user_id", user_id).execute().data
    if existing:
        supabase_admin.table("partner_preferences").update(data).eq("user_id", user_id).execute()
    else:
        data["user_id"] = user_id
        supabase_admin.table("partner_preferences").insert(data).execute()
    return SuccessResponse(data=data, message="Partner preferences updated")

# ==========================================
# PHOTO UPLOAD API
# ==========================================
@router.post("/me/photos/upload-url", response_model=SuccessResponse)
async def get_photo_upload_url(payload: PhotoUploadRequest, user: dict = Depends(get_current_user)):
    """Generate a secure signed URL for photo upload"""
    user_id = user.get("sub")
    
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if payload.file_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, WebP allowed.")

    file_extension = payload.file_name.split(".")[-1]
    file_path = f"{user_id}/{uuid.uuid4()}.{file_extension}"

    try:
        res = supabase_admin.storage.from_("profile-photos").create_signed_upload_url(file_path)
        supabase_admin.table("profile_photos").insert({
            "user_id": user_id,
            "file_path": file_path,
            "is_primary": False
        }).execute()

        return SuccessResponse(
            data={"upload_url": res["signed_url"], "file_path": file_path, "token": res["token"]},
            message="Upload URL generated successfully"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate URL: {str(e)}")

# ==========================================
# PARENT FLOW APIs
# ==========================================
@router.post("/me/link-parent", response_model=SuccessResponse)
async def link_parent(payload: LinkParentRequest, user: dict = Depends(get_current_user)):
    """Link a parent account to the user's profile"""
    user_id = user.get("sub")
    
    parent_res = supabase_admin.table("users").select("id").eq("email", payload.parent_email).execute()
    if not parent_res.data:
        raise HTTPException(status_code=404, detail="Parent email not found")
    
    parent_id = parent_res.data[0]["id"]
    supabase_admin.table("profiles").update({"parent_id": parent_id}).eq("user_id", user_id).execute()
    
    return SuccessResponse(data={}, message="Parent linked successfully")

@router.put("/me/approve", response_model=SuccessResponse)
async def approve_profile(user: dict = Depends(get_current_user)):
    """Parent approves the linked profiles"""
    role = user.get("role", "user") 
    if role not in ["parent_guardian", "super_admin"]:
        raise HTTPException(status_code=403, detail="Only parents can approve profiles")
    
    user_id = user.get("sub")
    
    try:
        res = supabase_admin.table("profiles").update({"is_parent_approved": True}).eq("parent_id", user_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="No linked profiles found to approve")
        return SuccessResponse(data=res.data, message="Profiles approved by parent")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to approve profile: {str(e)}")