# Task 2: 创建可执行规则库 (knowledge/rules/)

## 项目背景
视频审核系统的核心规则库。程序直接读取这些 JSON 文件执行规则匹配。不要创建多余文件。

## 工作目录
F:\Program Files\Video-fixer

## 通用规则 Schema
每个规则对象包含以下字段：
```json
{
  "rule_id": "唯一标识",
  "product_id": "关联产品ID，null表示通用",
  "rule_type": "brand_error | term_error | forbidden_claim | must_mention | model_mismatch",
  "correct_text": "正确写法",
  "wrong_patterns": ["错误写法列表"],
  "forbidden_patterns": ["禁用词列表"],
  "required_patterns": ["必提词列表"],
  "allowed_patterns": ["允许词列表"],
  "match_mode": "exact | regex",
  "severity": "critical | high | medium | low | warning",
  "action": "fail | warn | info",
  "explanation": "规则说明",
  "enabled": true
}
```

## 具体文件

### 1. knowledge/rules/products.json
产品定义，每个产品含 id, full_name, aliases, discriminators (include/exclude), key_selling_points, exclusive_selling_points：

- M5: full_name="韦思卡尔黑积木3.0净水器", aliases=["黑积木3.0","纯矿双饮净水器"], discriminators.include=["黑积木","纯矿双饮","RO膜","弱碱","净水器"], discriminators.exclude=["反重力","前置过滤器"], exclusive_selling_points=["杜邦陶氏RO膜","母婴认证","弱碱水","纯矿双轨","鲜矿水","矿物质水"]
- 85T: full_name="韦思卡尔反重力前置过滤器", aliases=["反重力前置过滤器"], discriminators.include=["反重力","前置过滤器","15吨"], discriminators.exclude=["净水器","RO膜","纯矿双饮"], exclusive_selling_points=["水驱滤盾","实时刮洗","360°旋喷反冲洗","疏水性抗污抑菌叠片滤芯"]
- 80T Pro: full_name="韦思卡尔全自动反重力前置过滤器", aliases=["全自动反重力前置过滤器"], discriminators.include=["全自动","反重力","前置过滤器","定时清洗"], discriminators.exclude=["净水器","RO膜"], exclusive_selling_points=["全自动","定时清洗","IPX5防水","活鳃式叠片滤芯","机身5级防水"]

### 2. knowledge/rules/brand_errors.json
品牌名错误，severity=critical, action=fail：
- 韦思卡尔 → wrong_patterns=["威思卡尔","维斯卡尔","韦斯卡"]
- 杜邦陶氏 → wrong_patterns=["杜邦道氏","杜邦涛氏","杜邦陶式"]

### 3. knowledge/rules/term_errors.json
术语错误，severity=high, action=fail：
- 85T: 活鳃叠片滤芯 → wrong_patterns=["活塞碟片滤芯","活腮叠片"]
- 85T: 净脏分离 → wrong_patterns=["净污分离"]
- 80T Pro: 活鳃式叠片滤芯 → wrong_patterns=["活塞碟片滤芯","活腮式叠片"]
- 通用: 载银抑菌母粒 → wrong_patterns=["载银抗菌母粒"]

### 4. knowledge/rules/forbidden_claims.json
禁用宣传语，severity=high, action=fail：
- 85T: forbidden_patterns=["包安装","免费安装"]
- 85T: forbidden_patterns=["杀菌率"]
- 80T Pro: forbidden_patterns=["杀菌率","直饮水"]
- M5: forbidden_patterns=["矿泉水"], allowed_patterns=["鲜矿水","矿物质水"]
- M5: forbidden_patterns=["cclc"]

### 5. knowledge/rules/must_mentions.json
必提项，severity=medium, action=warn：
- 85T: required_patterns=["15吨大通量","水驱滤盾","实时刮洗","360°旋喷反冲洗","疏水性抗污抑菌叠片滤芯"]
- 80T Pro: required_patterns=["IPX5防水效果","全自动"]

### 6. knowledge/rules/model_conflicts.json
型号冲突，severity=high, action=fail：
- 85T视频中出现M5卖点：product_a="85T", product_b="M5", conflict_patterns=["RO膜","母婴认证","弱碱水","纯矿双轨","鲜矿水","矿物质水"]
- 80T Pro视频中出现M5卖点：product_a="80T Pro", product_b="M5", conflict_patterns=["RO膜","母婴认证","弱碱水","纯矿双轨"]
- M5视频中出现前置过滤器卖点：product_a="M5", product_b="85T", conflict_patterns=["反重力","前置过滤器","15吨","水驱滤盾"]

### 7. knowledge/rules/rule_index.json
汇总索引，包含所有规则的 rule_id, rule_type, product_id, severity, action

## 要求
- JSON 格式必须 valid（可以用 python -m json.tool 验证）
- 所有 JSON 文件创建后运行验证
- 规则完整覆盖所有产品信息

## 验收
- 所有 7 个 JSON 文件创建完成
- 格式 valid
- 规则内容准确完整
