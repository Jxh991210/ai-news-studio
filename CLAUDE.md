# AI News Studio 项目工作协议

## 🔴 必须执行的第一个操作（每次对话开始时）

在做任何其他事情之前，立即按顺序执行以下操作：

1. **查询当前知识图谱状态**：
   ```bash
   python3 script/ontology.py list --type Task
   python3 script/ontology.py list --type PythonModule
   python3 script/ontology.py list --type Document
   python3 script/ontology.py list --type DevelopmentEvent
   ```

2. **验证图谱一致性**：
   ```bash
   python3 script/ontology.py validate
   ```

3. **只有完成以上步骤后，才能回应用户的需求！**

## 核心原则
**每次开发操作都必须更新 Ontology 知识图谱！**

## 必须遵守的工作流程

### 1. 接收需求时
- 先查询现有的 Task 实体
- 创建新的 Task 实体（如果是新需求）
- 记录需求内容和优先级

### 2. 代码修改前
- 查询当前的知识图谱状态
- 分析需要修改哪些模块
- 记录修改计划

### 3. 代码修改后
- **自动创建/更新相关的 PythonModule/PythonEntity 实体**
- **自动创建 DevelopmentEvent 实体记录本次修改**
- **自动创建 CodeChange 实体记录具体的文件变更**
- **自动创建关系**：modifies、includes、affects 等
- 运行 `python3 script/ontology.py validate` 验证图谱一致性

### 4. 任务完成时
- 更新 Task 实体的 status 为 completed
- 记录完成时间和结果

## 必须使用的 Ontology 命令

```bash
# 查询现有状态
python3 script/ontology.py list --type Task
python3 script/ontology.py list --type PythonModule

# 创建开发事件
python3 script/ontology.py create --type DevelopmentEvent \
  --props '{"name":"修改热点采集模块","type":"commit","timestamp":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","actor":"Claude","result":"success"}'

# 创建代码变更
python3 script/ontology.py create --type CodeChange \
  --props '{"file":"hotspot_collector.py","type":"modify","commit":"dev_$(date +%s)","lines_added":15,"lines_deleted":3}'

# 验证图谱
python3 script/ontology.py validate
```

## 自主决策权限

✅ **你可以自主执行以下操作，无需额外确认**：
- 追加新的实体类型到 schema（使用 schema-append）
- 创建新的实体和关系
- 更新现有实体的属性
- 运行 validate 命令

✅ **每次使用 Edit/Write 工具后，立即更新 ontology**

## 知识图谱类型说明

### 已定义的类型
- **PythonModule**: Python 模块文件
- **PythonEntity**: 函数或类
- **Task**: 开发任务
- **Document**: 文档
- **Hotspot/Script/Audio/Video**: 内容生产相关
- **DevelopmentEvent**: 开发事件（commit/test/deploy）
- **CodeChange**: 代码变更（add/modify/delete）
- **GitCommit**: Git 提交记录
- **TestResult**: 测试结果

### 已定义的关系
- **imports**: 模块导入关系
- **contains**: 模块包含实体
- **modifies**: 任务/事件修改代码
- **generates**: 生产流程关系
- **uses**: 使用配置/资源
- **causes**: 事件因果关系
- **includes**: 提交包含变更
- **affects**: 变更影响实体

## 注意事项

⚠️ **不要忘记更新 ontology！**
⚠️ **修改代码后立即创建相应的实体和关系！**
⚠️ **每次操作后运行 validate 验证！**

## 参考文档

- 完整的 skill 定义：`skill/ontology.md`
- 查询指南：`reference/查询指南.md`
- API 参考：`reference/API参考.md`
- 可视化工具：`python3 visualizer.py`
