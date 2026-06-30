from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routers import student_router, attendance_router, face_encoding_router, auth_router, program_router, semester_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AttendAI - Face Recognition Attendance System"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Include routers
app.include_router(auth_router.router)
app.include_router(student_router.router)
app.include_router(face_encoding_router.router)
app.include_router(attendance_router.router)
app.include_router(program_router.router)
app.include_router(semester_router.router)

@app.get("/")
def root():
    return {
        "message": "AttendAI API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}