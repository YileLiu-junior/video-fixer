# Task 13: OCR 引擎替换为 PaddleOCR

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的 OCR 引擎。当前使用 DeepSeek-OCR（已 segfault），需要替换为 PaddleOCR。

## 依赖
- paddlepaddle-gpu==3.3.0 已安装在项目 venv（F:\Program Files\Video-fixer\.venv\）
- paddleocr 已安装在项目 venv
- 使用 `F:\Program Files\Video-fixer\.venv\Scripts\python.exe` 运行

## 重要：Windows DLL 路径修复
PaddlePaddle 在 Windows 上需要设置 DLL 搜索路径。在初始化时添加：
```python
import os
site_pkg = os.path.dirname(os.path.dirname(paddle.__file__))  # site-packages
nvidia_dirs = [
    'nvidia/cuda_runtime/bin', 'nvidia/cublas/bin', 'nvidia/cudnn/bin',
    'nvidia/cusparse/bin', 'nvidia/cufft/bin', 'nvidia/curand/bin', 'nvidia/nvjitlink/bin',
    'torch/lib',
]
for d in nvidia_dirs:
    p = os.path.join(site_pkg, d)
    if os.path.exists(p):
        os.add_dll_directory(p)
```

## 重要：PaddleOCR 3.5.0 API 变化
- PaddleOCR 3.5.0 不支持直接输入视频，只支持图片和 PDF
- 没有 `use_gpu` 参数（自动检测 GPU）
- 没有 `use_angle_cls` 参数（改用 `use_textline_orientation=True`）
- OCR 结果格式：`[[x1,y1,x2,y2,x3,y3,x4,y4], (text, confidence)]`
- 坐标需要转为 (x1,y1,x2,y2) bbox 格式

## 需求

修改 `app/extractors/ocr.py`，重写 OCRExtractor 类：

```python
from app.extractors.base import TextExtractor, TextSegment

class OCRExtractor(TextExtractor):
    def __init__(self):
        # 初始化 PaddleOCR 引擎
        # 设置 DLL 路径
        # self.ocr = PaddleOCR(lang='ch', use_textline_orientation=True)

    def _ocr_frame(self, image_path: str, timestamp: float) -> list[TextSegment]:
        # 用 PaddleOCR 识别单帧图片
        # result[0] 是识别结果
        # 每个元素: [四点坐标, (text, confidence)]
        # 四点坐标转 bbox (x1,y1,x2,y2)
        # 返回 TextSegment 列表

    async def extract(self, video_path: str) -> list[TextSegment]:
        # 调用 extract_frames 抽帧（1fps）
        # 对每帧调用 _ocr_frame
        # 合并相邻帧相同文本
        # 返回 list[TextSegment]
```

## 坐标转换
PaddleOCR 返回：[x1,y1,x2,y2,x3,y3,x4,y4]
需要的 bbox：(x1,y1,x2,y2) —— 即左上和右下角
```python
bbox = (points[0], points[1], points[4], points[5])
```

## 配置更新
1. 不需要 `.env` 中的 `OCR_MODEL_PATH`（已废弃）
2. `.env` 中增加 `OCR_ENGINE=paddle`
3. `app/config.py` 添加 OCR_ENGINE 配置项（从 .env 读取，默认 "paddle"）

## 现有 TextExtractor 接口（保持不变）
```python
class TextExtractor(ABC):
    @abstractmethod
    async def extract(self, video_path: str) -> list[TextSegment]:
        ...

@dataclass
class TextSegment:
    source: str = "ocr"
    text: str = ""
    timestamp_sec: float = 0.0
    confidence: float = 0.0
    bbox: tuple | None = None
    duration_sec: float | None = None
```

## 验收
- OCRExtractor 能初始化（PaddleOCR 加载成功）
- extract(video_path) 返回 list[TextSegment]
- 添加 `__init__.py` 到 extractors 目录（如果不存在）
