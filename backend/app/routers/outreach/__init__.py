"""
Outreach router - assembles email, company-fit, and automation sub-routers.
"""
from fastapi import APIRouter

from .email_routes import router as email_router
from .company_fit_routes import router as company_fit_router
from .automation_routes import router as automation_router

router = APIRouter()
router.include_router(email_router)
router.include_router(company_fit_router)
router.include_router(automation_router)
