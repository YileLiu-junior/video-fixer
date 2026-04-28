# Task 9: 更新路由与输出格式

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
API 路由需要适配新的 V2 输出格式。新 review.py 已经输出新格式，路由层只需确保错误处理和兼容性。

## 当前状态
- 路由文件：`app/routers/review.py`
- GET `/api/` → 首页（不变）
- POST `/api/review` → 审核接口（需要适配）

## 需求
1. POST `/api/review` 返回新 V2 格式（review.py 已输出新格式，路由不需要修改结构）
2. 确保 422/500 错误处理兼容
3. 确保 HTTPException 中包含中文错误信息
4. GET `/api/` 首页路由不变

## 当前代码
```python
@router.post("/review")
async def review_video(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件格式: {ext}")
    
    file_id = uuid4().hex
    save_path = UPLOAD_DIR / f"{file_id}{ext}"
    with open(save_path, "wb") as f:
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            save_path.unlink(missing_ok=True)
            raise HTTPException(400, "文件大小超过限制（最大500MB）")
        f.write(content)

    try:
        result = await run_review(str(save_path))
    finally:
        save_path.unlink(missing_ok=True)
    return result
```

## 验收
- POST 请求能正确返回新格式
- 错误处理正常
- 首页路由不受影响
