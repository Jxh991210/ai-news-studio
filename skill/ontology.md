---
name: ontology
description: 使用龙虾式记忆系统进行项目知识管理和代码开发。包含长期记忆（固定项目上下文）和短期记忆（知识图谱）。用于代码理解、任务追踪、影响分析、架构验证和协作支持。
---

# 龙虾式记忆系统

## 概览

Ontology 是一个强大的知识管理系统，采用**龙虾式记忆架构**：

### 核心特性
- **固定长期记忆**：存储项目概览、技术栈、团队信息等稳定信息
- **动态短期记忆**：使用知识图谱实时记录代码变更、任务状态、实体关系
- **规范接口**：提供统一的 CLI 和 Python API 用于知识操作
- **验证机制**：内置架构约束验证和一致性检查

## 使用场景

### 代码开发场景
- **新项目理解**：从长期记忆快速掌握项目背景
- **代码变更分析**：查询短期记忆了解变更影响
- **架构验证**：确保代码符合架构规范
- **任务追踪**：实时跟踪任务状态和负责人

### 协作支持场景
- **代码评审**：使用知识图谱分析变更影响
- **知识分享**：标准化的项目信息展示
- **团队协作**：统一的任务管理和进度追踪

## 接口

### CLI 操作

```bash
# 查询实体
python3 script/ontology.py query --type Hotspot

# 创建实体
python3 script/ontology.py create --type Task --props '{"name":"新功能开发","status":"pending"}'

# 创建关系
python3 script/ontology.py relate --from task_123 --rel generates --to script_456

# 验证图谱
python3 script/ontology.py validate
```

### Python API

```python
# 可以直接导入 script/ontology.py 中的函数使用
```

## 存储

### 文件结构
```
ai-news-studio/
├── skill/ontology.md        # Skill 定义文档
├── script/ontology.py        # CLI 接口
├── reference/
│   ├── 查询指南.md           # 查询操作指南
│   └── API参考.md            # 完整 API 文档
├── memory/ontology/
│   ├── graph.jsonl          # 短期记忆（知识图谱）
│   └── schema.yaml          # 约束定义
└── 长期记忆.md               # 长期记忆（固定项目上下文）
```

### 图结构示例
```jsonl
{"op":"create","entity":{"id":"hot_abc123","type":"Hotspot","properties":{"title":"AI 新闻","source":"知乎"}}}
{"op":"relate","from":"hot_abc123","rel":"generates","to":"script_def456"}
```

## 验证规则

### 实体约束
详见 `memory/ontology/schema.yaml` 定义的实体类型和约束。

### 关系约束
详见 `memory/ontology/schema.yaml` 定义的关系类型和约束。

## 最佳实践

### 长期记忆维护
- **保持更新**：定期更新项目概述和团队信息
- **精简内容**：只包含最重要的背景信息
- **规范格式**：使用 Markdown 标题和代码块

### 短期记忆管理
- **实时更新**：代码变更后立即更新知识图谱
- **定期验证**：使用 `validate` 命令检查一致性
- **语义化命名**：使用有意义的实体和关系类型

### 协作规范
- **查询优先**：先查询知识图谱再进行代码操作
- **验证代码**：提交前运行验证确保架构合规
- **记录变更**：重要变更及时更新长期记忆

## AI 自主管理说明

### 核心原则
- **自主决策**：AI 在需要时可以自动决定是否需要更新 ontology
- **即时执行**：发现缺失类型或属性时，立即使用 `schema-append` 命令
- **无需确认**：在执行代码修改前自动查询并更新 ontology

### 自主操作流程

#### 1. 代码分析
```
AI 在进行代码修改前，会：
1. 读取相关文件分析当前架构
2. 查询现有 ontology 类型和关系
3. 识别缺失的实体类型或属性
```

#### 2. 自动追加 Schema
```python
# 示例：AI 发现需要 Image 类型时，会自动执行
python3 script/ontology.py schema-append --data '{
  "types": {
    "Image": {
      "label": "图片素材",
      "required": ["path", "width", "height"],
      "properties": {
        "path": "文件路径",
        "width": "宽度",
        "height": "高度",
        "source": "来源（pexels/unsplash）"
      }
    }
  }
}'
```

#### 3. 实时更新知识图谱
```bash
# 代码修改后，自动创建相应的实体和关系
python3 script/ontology.py create --type PythonModule --props '{"name":"image_processor","file":"src/image_processor.py"}'
```

### 触发条件

AI 会在以下场景自动更新 ontology：
- **新增文件**：创建新的 Python 模块或资源文件时
- **修改接口**：函数签名、类属性发生变化时
- **数据流程变更**：Hotspot → Script → Audio → Video 流转变化时
- **业务逻辑扩展**：新增功能需要新的实体类型时
- **开发事件**：每次代码操作时记录开发过程

## 开发过程记录

### 记录内容

开发过程将作为知识图谱的重要组成部分，记录以下内容：

#### 1. 开发事件（DevelopmentEvent）
```
- commit: 提交代码
- test: 运行测试
- deploy: 部署
- debug: 调试
```

#### 2. 代码变更（CodeChange）
```
- add: 新增文件
- modify: 修改文件
- delete: 删除文件
- rename: 重命名文件
```

#### 3. Git 提交（GitCommit）
```
- 提交哈希
- 作者
- 时间
- 信息
- 分支
```

#### 4. 测试结果（TestResult）
```
- 测试类型
- 状态
- 执行时间
- 错误信息
```

### 关系网络

开发事件与其他实体的关系：

```
DevelopmentEvent
  ├─ causes → 导致下一个 DevelopmentEvent
  └─ includes → CodeChange

CodeChange
  └─ affects → PythonModule/PythonEntity

GitCommit
  ├─ includes → CodeChange
  └─ commits → Task

TestResult
  └─ tests → PythonModule
```

### 使用场景

#### 回溯开发历史
```bash
# 查询某次提交的变更
python3 script/ontology.py related --id commit_abc123 --rel includes

# 查询任务相关的提交
python3 script/ontology.py related --id task_456 --rel commits --dir incoming
```

#### 分析开发流程
```bash
# 查看开发事件时序
python3 script/ontology.py list --type DevelopmentEvent

# 分析测试覆盖率
python3 script/ontology.py related --id mod_main --rel tests --dir incoming
```

#### 影响分析
```bash
# 分析代码变更影响
python3 script/ontology.py related --id change_xyz --rel affects
```

### AI 自主记录

AI 在开发过程中会自动：

1. **代码编辑时**：创建 CodeChange 实体
2. **任务完成时**：创建 DevelopmentEvent 并关联
3. **Git 提交时**：记录 GitCommit 和包含的变更
4. **测试运行时**：记录 TestResult 结果

无需手动操作，AI 会自主维护开发过程的完整记录。

### 验证机制

```bash
# 每次操作后自动验证
python3 script/ontology.py validate
```

### 权限说明

✅ **完全授权**：AI 已获得完整权限执行所有 ontology 操作
✅ **自主执行**：无需额外确认，直接执行 `schema-append` 和 `create` 命令
✅ **安全边界**：所有操作限制在项目工作区范围内

## 相关技能

- `elite-longterm-memory`：长期记忆管理
- `hierarchical-delegator`：任务分发
- `quality-gate-loop`：质量检查

## 集成

### 代码管理系统
```yaml
# 在 settings.json 中配置
{
  "hooks": {
    "before_prompt": [
      "cat /path/to/长期记忆.md"
    ]
  }
}
```

### CI/CD 流程
```bash
# 在 pipeline 中添加验证
python3 script/ontology.py validate
```

## 故障排除

### 常见问题

1. **无法找到长期记忆**
   - 确保 `长期记忆.md` 文件存在于项目根目录
   - 检查路径配置是否正确

2. **验证错误**
   - 查看具体错误信息
   - 检查实体属性和关系类型是否符合规范

3. **查询返回空**
   - 验证图结构：`validate`
   - 检查查询条件是否正确
