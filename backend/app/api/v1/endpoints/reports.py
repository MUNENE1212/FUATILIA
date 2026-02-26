"""
Reports endpoints
Business reports generation
TODO: Implement
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_reports():
    """Get available reports"""
    return {"message": "TODO: Implement reports listing"}

@router.get("/sales")
async def get_sales_report():
    """Get sales report"""
    return {"message": "TODO: Implement sales report"}

@router.get("/inventory")
async def get_inventory_report():
    """Get inventory report"""
    return {"message": "TODO: Implement inventory report"}
