"""Chat & Messaging APIs (§6)"""
from fastapi import APIRouter, Depends, HTTPException
from app.middleware.dependencies import get_current_user
from app.schemas.common import SuccessResponse
from app.schemas.chat import MessageCreate, ChatCreate, ChatMediaUploadRequest
from app.supabase_client import supabase_admin
from datetime import datetime, timezone, timedelta
import uuid

router = APIRouter(prefix="/chats", tags=["chats"])

# ==========================================
# GET CHATS (ACTIVE & ARCHIVED)
# ==========================================
@router.get("", response_model=SuccessResponse)
async def get_my_chats(user: dict = Depends(get_current_user)):
    """Get active chats (last 24 hours)"""
    user_id = user.get("sub")
    res = supabase_admin.table("chats").select("*").or_(f"participant1_id.eq.{user_id},participant2_id.eq.{user_id}").eq("is_archived", False).execute()
    return SuccessResponse(data=res.data, message="Active chats fetched")

@router.get("/archived", response_model=SuccessResponse)
async def get_archived_chats(user: dict = Depends(get_current_user)):
    """Get archived chats (older than 24 hours)"""
    user_id = user.get("sub")
    res = supabase_admin.table("chats").select("*").or_(f"participant1_id.eq.{user_id},participant2_id.eq.{user_id}").eq("is_archived", True).execute()
    return SuccessResponse(data=res.data, message="Archived chats fetched")

# ==========================================
# START CHAT
# ==========================================
@router.post("/start", response_model=SuccessResponse)
async def start_chat(payload: ChatCreate, user: dict = Depends(get_current_user)):
    """Start a chat with a matched user"""
    user_id = user.get("sub")
    receiver_id = str(payload.receiver_id)

    if user_id == receiver_id:
        raise HTTPException(status_code=400, detail="Cannot chat with yourself")

    existing = supabase_admin.table("chats").or_(
        f"and(participant1_id.eq.{user_id},participant2_id.eq.{receiver_id}),and(participant1_id.eq.{receiver_id},participant2_id.eq.{user_id})"
    ).execute()

    if existing.data:
        chat = existing.data[0]
        if chat.get("is_archived"):
            supabase_admin.table("chats").update({"is_archived": False, "last_message_at": datetime.now(timezone.utc).isoformat()}).eq("id", chat["id"]).execute()
            return SuccessResponse(data=chat, message="Archived chat reactivated")
        
        return SuccessResponse(data=chat, message="Chat already exists")

    new_chat = supabase_admin.table("chats").insert({
        "participant1_id": user_id,
        "participant2_id": receiver_id
    }).execute()

    return SuccessResponse(data=new_chat.data[0], message="Chat started successfully")

# ==========================================
# MESSAGES APIs
# ==========================================
@router.get("/{chat_id}/messages", response_model=SuccessResponse)
async def get_messages(chat_id: str, user: dict = Depends(get_current_user)):
    """Get messages for a specific chat"""
    user_id = user.get("sub")
    
    chat = supabase_admin.table("chats").select("*").eq("id", chat_id).or_(f"participant1_id.eq.{user_id},participant2_id.eq.{user_id}").execute()
    if not chat.data:
        raise HTTPException(status_code=403, detail="Access denied to this chat")

    messages = supabase_admin.table("messages").select("*").eq("chat_id", chat_id).eq("is_deleted", False).order("created_at", desc=False).execute()
    
    return SuccessResponse(data=messages.data, message="Messages fetched")

@router.post("/{chat_id}/messages", response_model=SuccessResponse)
async def send_message(chat_id: str, payload: MessageCreate, user: dict = Depends(get_current_user)):
    """Send a message to a chat"""
    user_id = user.get("sub")
    
    chat = supabase_admin.table("chats").select("*").eq("id", chat_id).or_(f"participant1_id.eq.{user_id},participant2_id.eq.{user_id}").execute()
    if not chat.data:
        raise HTTPException(status_code=403, detail="Access denied to this chat")

    msg_data = {
        "chat_id": chat_id,
        "sender_id": user_id,
        "content": payload.content,
        "message_type": payload.message_type,
        "file_url": payload.file_url
    }
    
    new_msg = supabase_admin.table("messages").insert(msg_data).execute()
    
    supabase_admin.table("chats").update({
        "last_message_at": datetime.now(timezone.utc).isoformat(),
        "is_archived": False 
    }).eq("id", chat_id).execute()

    return SuccessResponse(data=new_msg.data[0], message="Message sent")

@router.delete("/{chat_id}/messages/{message_id}", response_model=SuccessResponse)
async def delete_message(chat_id: str, message_id: str, user: dict = Depends(get_current_user)):
    """Delete a message (Soft Delete)"""
    user_id = user.get("sub")
    
    msg = supabase_admin.table("messages").select("*").eq("id", message_id).eq("chat_id", chat_id).eq("sender_id", user_id).execute()
    if not msg.data:
        raise HTTPException(status_code=404, detail="Message not found or you are not the sender")

    supabase_admin.table("messages").update({"is_deleted": True}).eq("id", message_id).execute()
    
    return SuccessResponse(data={}, message="Message deleted successfully")

# ==========================================
# CHAT MEDIA UPLOAD API
# ==========================================
@router.post("/{chat_id}/upload-url", response_model=SuccessResponse)
async def get_chat_upload_url(chat_id: str, payload: ChatMediaUploadRequest, user: dict = Depends(get_current_user)):
    """Generate a secure signed URL for uploading chat media (images/files)"""
    user_id = user.get("sub")
    
    # Check if user is part of this chat
    chat = supabase_admin.table("chats").select("*").eq("id", chat_id).or_(f"participant1_id.eq.{user_id},participant2_id.eq.{user_id}").execute()
    if not chat.data:
        raise HTTPException(status_code=403, detail="Access denied to this chat")

    # Validate file type (Security Check)
    allowed_types = ["image/jpeg", "image/png", "image/webp", "application/pdf", "audio/mpeg"]
    if payload.file_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, WebP, PDF, Audio allowed.")

    file_extension = payload.file_name.split(".")[-1]
    file_path = f"chat_{chat_id}/{uuid.uuid4()}.{file_extension}"

    try:
        # Create signed upload URL for 'chat-media' bucket
        res = supabase_admin.storage.from_("chat-media").create_signed_upload_url(file_path)
        
        return SuccessResponse(
            data={
                "upload_url": res["signed_url"],
                "file_path": file_path,
                "token": res["token"]
            },
            message="Chat media upload URL generated"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate URL: {str(e)}")