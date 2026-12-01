from app.controllers.auth_controller import router as auth_router
from app.controllers.care_controller import router as care_router
from app.controllers.dashboard_controller import router as dashboard_router
from app.controllers.feeding_controller import router as feeding_router
from app.controllers.health_controller import router as health_router
from app.controllers.medication_controller import router as medication_router
from app.controllers.pet_controller import router as pet_router
from app.controllers.reference_controller import router as reference_router
from app.controllers.reminder_controller import router as reminder_router
from app.controllers.vet_controller import router as vet_router

__all__ = [
    "auth_router",
    "reference_router",
    "pet_router",
    "feeding_router",
    "medication_router",
    "health_router",
    "care_router",
    "reminder_router",
    "dashboard_router",
    "vet_router",
]
