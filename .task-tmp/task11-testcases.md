# Task 11: 创建测试用例

## 工作目录
F:\Program Files\Video-fixer

## 项目上下文
视频审核系统的测试用例，用于验证规则引擎和管线逻辑。

## 需求

在 `knowledge/cases/` 目录下创建 3 个 JSON 文件：

### 1. knowledge/cases/positive_cases.json
至少 6 个应通过的案例（每个产品 2 个），格式：
```json
{
  "case_id": "M5_POS_001",
  "product_id": "M5",
  "description": "M5 正确话术",
  "ocr_text": "韦思卡尔黑积木3.0净水器采用杜邦陶氏RO膜...",
  "expected_status": "pass",
  "expected_rules": []
}
```

### 2. knowledge/cases/negative_cases.json
至少 9 个应拒绝的案例（每个产品 3 个，覆盖 brand_error、term_error、forbidden_claim），格式：
```json
{
  "case_id": "85T_NEG_001",
  "product_id": "85T",
  "description": "85T 术语错误：活塞碟片",
  "ocr_text": "韦思卡尔反重力前置过滤器采用活塞碟片滤芯...",
  "expected_status": "fail",
  "expected_rules": ["term_error_85t_huosai_filter"]
}
```

### 3. knowledge/cases/regression_cases.json
至少 3 个回归案例，覆盖已修复的 bug。

## 测试场景参考
### M5
- POS: 正确包含杜邦陶氏RO膜、母婴认证、弱碱水、鲜矿水等
- NEG brand: "威思卡尔黑积木3.0"
- NEG term: "载银抗菌母粒"
- NEG claim: "矿泉水"

### 85T
- POS: 包含15吨大通量、水驱滤盾、活鳃叠片滤芯等
- NEG term: "活塞碟片滤芯"
- NEG term: "净污分离"
- NEG claim: "包安装"

### 80T Pro
- POS: 包含全自动、定时清洗、IPX5防水等
- NEG brand: "维斯卡尔全自动反重力"
- NEG claim: "杀菌率"
- NEG conflict: 出现"RO膜"（M5卖点）

## 验收
- 所有 JSON 文件格式 valid
- 用例覆盖 3 个产品
- negative 用例覆盖所有 3 种审核原因
