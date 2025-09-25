from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ReviewCreate(BaseModel):
    product_id: str
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_email: str
    rating: int = Field(..., ge=1, le=5)
    advantages: Optional[str] = None
    disadvantages: Optional[str] = None
    comment: str

class ReviewPhoto(BaseModel):
    id: str
    thumb_url: str
    full_url: str

class ReviewResponse(BaseModel):
    id: str
    user_name: str
    rating: int
    advantages: Optional[str] = None
    disadvantages: Optional[str] = None
    comment: str
    created_at: datetime
    photos: List[ReviewPhoto] = []

class ReviewModerateRequest(BaseModel):
    status: str  # "approved" или "rejected"
    moderator_comment: Optional[str] = None

class AdminReviewPhoto(BaseModel):
    id: str
    thumb_url: str
    full_url: str

class AdminReviewResponse(BaseModel):
    id: str
    product_id: str
    user_id: Optional[str]
    user_name: str
    user_email: str
    rating: int
    advantages: Optional[str] = None
    disadvantages: Optional[str] = None
    comment: str
    status: str
    moderator_comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    moderated_at: Optional[datetime] = None
    photos: List[AdminReviewPhoto] = []