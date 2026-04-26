from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def root():
    return {"message": "视频审核系统 API"}
