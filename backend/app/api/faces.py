from datetime import datetime
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.schemas.face import EnrollRequest, EnrollResponse, VerifyRequest, VerifyResponse
from app.services.face_recognition import enroll_embeddings, verify
from app.services.crypto import encrypt_embedding, decrypt_embedding
from app.models.face_template import FaceTemplate
from app.models.verification_history import VerificationHistory
from app.models.audit_log import AuditLog
from app.dependencies import get_current_user
from app.core.exceptions import FaceException, NotFoundException
from app.config import get_settings
import uuid

router = APIRouter(prefix="/faces", tags=["Face Recognition"])
settings = get_settings()


@router.post("/enroll", response_model=EnrollResponse)
async def enroll_face(
    body: EnrollRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if len(body.images) < 3:
        raise FaceException("Minimum 3 images required for enrollment")
    if len(body.images) > settings.MAX_ENROLL_IMAGES:
        raise FaceException(f"Maximum {settings.MAX_ENROLL_IMAGES} images allowed")

    mean_emb, quality = enroll_embeddings(body.images)
    enc_bytes, iv = encrypt_embedding(mean_emb)

    # Upsert template
    result = await db.execute(
        select(FaceTemplate).where(FaceTemplate.user_id == current_user.id)
    )
    template = result.scalar_one_or_none()

    if template:
        template.embedding_enc = enc_bytes
        template.encryption_iv = iv
        template.image_count = len(body.images)
        template.quality_score = quality
    else:
        template = FaceTemplate(
            user_id=current_user.id,
            embedding_enc=enc_bytes,
            encryption_iv=iv,
            image_count=len(body.images),
            quality_score=quality,
        )
        db.add(template)

    current_user.face_enrolled = True
    current_user.status = "ACTIVE"

    db.add(AuditLog(
        event_type="FACE_ENROLL",
        actor_id=current_user.id,
        metadata={"image_count": len(body.images), "quality": quality},
    ))

    return EnrollResponse(
        message="Face enrolled successfully",
        image_count=len(body.images),
        quality_score=round(quality, 3),
    )


@router.post("/verify", response_model=VerifyResponse)
async def verify_face(
    body: VerifyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    target_id = body.user_id or current_user.id

    # Load template
    result = await db.execute(
        select(FaceTemplate).where(FaceTemplate.user_id == target_id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise NotFoundException("No face template found. Please enroll first.")

    stored_emb = decrypt_embedding(template.embedding_enc, template.encryption_iv)

    vresult = verify(body.image, stored_emb, threshold=settings.SIMILARITY_THRESHOLD)

    # Persist result
    verification_id = str(uuid.uuid4())
    history = VerificationHistory(
        id=verification_id,
        user_id=target_id,
        result=vresult["result"],
        similarity_score=vresult["similarity_score"],
        threshold_used=vresult["threshold"],
        processing_ms=vresult["processing_ms"],
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.add(history)

    return VerifyResponse(
        **vresult,
        verification_id=verification_id,
        timestamp=datetime.utcnow().isoformat() + "Z",
    )


@router.get("/status")
async def enroll_status(current_user=Depends(get_current_user)):
    return {
        "face_enrolled": current_user.face_enrolled,
        "status": current_user.status,
    }


@router.delete("/template")
async def delete_template(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(FaceTemplate).where(FaceTemplate.user_id == current_user.id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise NotFoundException("No template to delete")

    await db.delete(template)
    current_user.face_enrolled = False
    current_user.status = "PENDING"
    db.add(AuditLog(event_type="FACE_TEMPLATE_DELETED", actor_id=current_user.id))
    return {"message": "Face template deleted. Please re-enroll."}