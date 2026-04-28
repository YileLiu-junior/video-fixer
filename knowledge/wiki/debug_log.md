# 调试日志

记录系统开发、调试过程中发现和修复的问题。

---

## 2026-04-28

### PaddleOCR 输出格式不兼容

- **时间**: 17:17 - 17:20
- **现象**: OCR 返回 0 个文字段，管线报 "OCR文本为空"
- **根因**: PaddleOCR 3.5.0 输出格式从旧版 `list[list]`（`[[points, (text, conf)], ...]`）改为 `list[dict]`（`[{"rec_texts": [...], "rec_scores": [...], "rec_polys": [...]}]`），`_parse_ocr_item()` 和 `_flatten_points()` 始终返回 None
- **修复**: 重写 `_ocr_frame()`，直接读取 `page["rec_texts"]` / `rec_scores` / `rec_polys`；删除不再使用的 `_parse_ocr_item()` 和 `_flatten_points()`；新增 `_poly_to_bbox()` 处理 polygon→bbox 转换
- **涉及文件**: `app/extractors/ocr.py`

---

### Windows asyncio 子进程 NotImplementedError

- **时间**: 17:08
- **现象**: POST `/api/review` 返回 500，服务端报 `NotImplementedError`
- **根因**: Windows 默认 SelectorEventLoop 不支持 `asyncio.create_subprocess_exec()`，只有 `ProactorEventLoop` 支持。尝试在 `main.py` 设置 `WindowsProactorEventLoopPolicy()` 无效，因为 uvicorn 内部使用的不是该循环
- **修复**: `extract_frames()` 和 `get_video_duration()` 从 asyncio subprocess 改为 `ThreadPoolExecutor` + 同步 `subprocess.run()`，和 PaddleOCR 线程池方案一致
- **涉及文件**: `app/services/video.py`

---

### Jinja2/Starlette 模板引擎兼容性

- **时间**: 16:37 - 16:52
- **现象**: 访问首页 `GET /api/` 返回 500，报 `TypeError: unhashable type: 'dict'`
- **根因**: Jinja2 3.1.6 与 Starlette 1.0.0 的 `Jinja2Templates` 包装器存在缓存键兼容问题，`Environment.cache.get()` 收到 dict 类型的 cache_key
- **修复**: 降级 Jinja2 到 3.0.3；绕过 Starlette 的 `Jinja2Templates`，改用 `jinja2.Environment` + 自定义 `_render_template()` 返回 `HTMLResponse`
- **涉及文件**: `app/routers/review.py`

---

### ProductRouter conflicting_signals 误歧义

- **时间**: 16:16 - 16:27
- **现象**: 80T Pro 文本因包含 "RO膜"（在 exclude discriminators 中）导致产品路由判定为 ambiguous，product_id 为 None，ConflictChecker 跳过后无法检测到型号冲突
- **根因**: `_ambiguous_candidates()` 中 `conflicting_signals` 逻辑将 exclude 匹配当作歧义信号。但 exclude 已通过分数扣减体现，额外引入歧义层导致别名匹配时的误判
- **修复**: 移除 `conflicting_signals` 检查，仅保留分数差距判断
- **涉及文件**: `app/services/product_router.py`

---

### RuleEngine 错误匹配 model_mismatch 规则

- **时间**: 16:09 - 16:14
- **现象**: 正例（如 M5 文本含 "RO膜"）被 `model_mismatch_85t_contains_m5_points` 规则误拦截
- **根因**: `_match_patterns()` 包含 `conflict_patterns`，同时 model_conflicts.json 中规则同时设置了 `wrong_patterns` / `forbidden_patterns` / `conflict_patterns` 三个字段。RuleEngine 匹配所有 pattern，绕过了 ConflictChecker 的 `product_a` 校验
- **修复**: `_match_patterns()` 移除 `conflict_patterns`；`_evaluate_text_with_context()` 跳过 `rule_type == "model_mismatch"` 的规则
- **涉及文件**: `app/services/rule_engine.py`

---

### 80T Pro 缺少产品别名

- **时间**: 16:22
- **现象**: 文本 "韦思卡尔80T Pro全自动反重力前置过滤器" 因全称 "韦思卡尔全自动反重力前置过滤器" 无法匹配（"80T Pro" 插在中间），产品路由识别失败
- **根因**: 80T Pro 的 `aliases` 只有 "全自动反重力前置过滤器"，没有 "80T Pro" 或 "80T"
- **修复**: 在 `aliases` 中添加 "80T Pro" 和 "80T"
- **涉及文件**: `knowledge/rules/products.json`

---

### 前端审核加载状态不显示

- **时间**: 17:00 - 17:05
- **现象**: 上传视频后按钮无任何反馈，用户不知道审核正在进行
- **根因**: `hx-indicator="#spinner"` 指向已删除的 `#spinner` div（spinner 移到了按钮内部）；CSS 中 `.htmx-indicator` 使用 `display:none` 但 HTMX 只切换 opacity 不切换 display
- **修复**: `hx-indicator` 改为 `"this"`（指向 form 自身）；CSS 用 `.htmx-request .htmx-indicator { display: inline-flex }` 控制显示；按钮内部用 `btn-text` / `.htmx-indicator` 两个 span 切换文字
- **涉及文件**: `app/templates/index.html`
