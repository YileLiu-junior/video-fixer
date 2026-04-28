# Task 3: TextNormalizer 模块

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的一部分。OCR 识别出的文本可能包含全角字符、多余空格、不统一的标点等，需要在规则匹配前做归一化。

## 依赖
- `app/services/` 目录已存在
- TextSegment 数据结构定义在 `app/extractors/ocr.py`（或 `app/models/` 下，可参考现有代码）

## 需求

创建 `app/services/text_normalizer.py`：

```python
class TextNormalizer:
    @staticmethod
    def normalize(text: str) -> str
        # 全角英数字 → 半角（如 １２３ → 123, ＡＢＣ → ABC）
        # 全角空格 → 半角
        # 多个连续空格 → 一个空格
        # 全角标点 → 半角（但中文句号、逗号等保留，如"。"、"，"保留）
        # 去除首尾空白
        # 返回清洗后的文本

    def normalize_segments(self, segments: list) -> list
        # 对每个 segment.text 调用 normalize()
        # 返回新的 segments 列表（不修改原对象）
        # segment 类型是 TextSegment（有 .text 属性）
```

## 验证
```python
# 测试用例：
assert TextNormalizer.normalize("１２３") == "123"
assert TextNormalizer.normalize("ＡＢＣ") == "ABC"
assert TextNormalizer.normalize("test  text") == "test text"
assert TextNormalizer.normalize("  hello  ") == "hello"
assert TextNormalizer.normalize("hello，world") == "hello,world"
```

## 验收
- 文本归一化功能正常
- 不修改原 segment 对象
- 所有测试通过
