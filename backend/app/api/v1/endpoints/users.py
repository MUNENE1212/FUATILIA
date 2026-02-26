"""
User management endpoints
User CRUD operations
TODO: Implement
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_users():
    """Get all users"""
    return {"message": "TODO: Implement user listing"}

@router.get("/{id}")
async def get_user(id: int):
    """Get user by ID"""
    return {"message": "TODO: Implement get user"}
