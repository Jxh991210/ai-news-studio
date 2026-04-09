# Ontology API 参考

## 概览

本文档提供知识图谱操作的完整 API 参考。

## CLI 命令列表

### 实体操作

| 命令 | 描述 |
|-----|------|
| `create` | 创建新实体 |
| `get` | 根据 ID 获取实体 |
| `query` | 查询实体 |
| `list` | 列出实体 |
| `update` | 更新实体 |
| `delete` | 删除实体 |

### 关系操作

| 命令 | 描述 |
|-----|------|
| `relate` | 创建实体间关系 |
| `related` | 查询关联实体 |

### 验证和 Schema 操作

| 命令 | 描述 |
|-----|------|
| `validate` | 验证图结构 |
| `schema-append` | 追加/合并 schema 片段 |

## CLI 命令详细说明

### create - 创建实体

```bash
python3 script/ontology.py create \
  --type <实体类型> \
  --props '<属性 JSON>' \
  [--id <实体 ID>] \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 创建热点
python3 script/ontology.py create \
  --type Hotspot \
  --props '{"title":"AI 新闻", "source":"知乎", "hot_value": 85}'

# 创建任务
python3 script/ontology.py create \
  --type Task \
  --props '{"name":"新功能开发","status":"pending","priority":"high"}'

# 创建配置
python3 script/ontology.py create \
  --type Config \
  --id config_api \
  --props '{"name":"API 配置","section":"api","value":"https://api.example.com"}'
```

### get - 获取实体

```bash
python3 script/ontology.py get \
  --id <实体 ID> \
  [--graph <图文件路径>]
```

**示例：**
```bash
python3 script/ontology.py get --id hot_abc123
python3 script/ontology.py get --id config_api
```

### query - 查询实体

```bash
python3 script/ontology.py query \
  [--type <实体类型>] \
  [--where '<过滤条件 JSON>'] \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 查询所有热点
python3 script/ontology.py query --type Hotspot

# 查询高热度热点
python3 script/ontology.py query \
  --type Hotspot \
  --where '{"hot_value": {"$gt": 80}}'

# 查询待办任务
python3 script/ontology.py query \
  --type Task \
  --where '{"status":"pending"}'
```

### list - 列出实体

```bash
python3 script/ontology.py list \
  [--type <实体类型>] \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 列出所有实体
python3 script/ontology.py list

# 列出特定类型的实体
python3 script/ontology.py list --type Hotspot
python3 script/ontology.py list --type Task
```

### update - 更新实体

```bash
python3 script/ontology.py update \
  --id <实体 ID> \
  --props '<属性 JSON>' \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 更新任务状态
python3 script/ontology.py update \
  --id task_456 \
  --props '{"status":"in_progress"}'

# 更新热点信息
python3 script/ontology.py update \
  --id hot_abc123 \
  --props '{"hot_value": 90, "content": "AI 新闻内容"}'
```

### delete - 删除实体

```bash
python3 script/ontology.py delete \
  --id <实体 ID> \
  [--graph <图文件路径>]
```

**示例：**
```bash
python3 script/ontology.py delete --id task_456
```

### relate - 创建关系

```bash
python3 script/ontology.py relate \
  --from <源实体 ID> \
  --rel <关系类型> \
  --to <目标实体 ID> \
  [--props '<关系属性 JSON>'] \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 热点产生口播文案
python3 script/ontology.py relate \
  --from hot_abc123 \
  --rel generates \
  --to script_def456

# 任务修改代码
python3 script/ontology.py relate \
  --from task_456 \
  --rel modifies \
  --to mod_hotspot

# 使用配置的模块
python3 script/ontology.py relate \
  --from mod_api \
  --rel uses \
  --to config_api
```

### related - 查询关联实体

```bash
python3 script/ontology.py related \
  --id <实体 ID> \
  [--rel <关系类型>] \
  [--dir <方向: outgoing|incoming|both>] \
  [--graph <图文件路径>]
```

**示例：**
```bash
# 查询热点产生的文案（outgoing）
python3 script/ontology.py related \
  --id hot_abc123 \
  --rel generates

# 查询使用配置的模块（incoming）
python3 script/ontology.py related \
  --id config_api \
  --rel uses \
  --dir incoming

# 查询任务的所有关系（双向）
python3 script/ontology.py related \
  --id task_456 \
  --dir both
```

### validate - 验证图结构

```bash
python3 script/ontology.py validate \
  [--graph <图文件路径>] \
  [--schema <schema 文件路径>]
```

**示例：**
```bash
python3 script/ontology.py validate
```

### schema-append - 追加/合并 schema 片段

```bash
python3 script/ontology.py schema-append \
  --data '<schema 片段 JSON>' \
  [--schema <schema 文件路径>]
```

**示例：**
```bash
python3 script/ontology.py schema-append \
  --data '{
    "types": {
      "Image": {
        "required": ["path", "width", "height"]
      }
    }
  }'
```

## Python API

### 导入

```python
from script.ontology import (
    create_entity,
    get_entity,
    query_entities,
    list_entities,
    update_entity,
    delete_entity,
    create_relation,
    get_related,
    validate_graph,
    load_graph
)
```

### 函数参考

#### create_entity(type_name, properties, graph_path, entity_id=None)

创建新实体。

**参数：**
- `type_name`: 实体类型
- `properties`: 实体属性字典
- `graph_path`: 图文件路径
- `entity_id`: 可选的实体 ID（自动生成如果未提供）

**返回：** 创建的实体字典

#### get_entity(entity_id, graph_path)

根据 ID 获取实体。

**参数：**
- `entity_id`: 实体 ID
- `graph_path`: 图文件路径

**返回：** 实体字典或 None

#### query_entities(type_name, where, graph_path)

查询实体。

**参数：**
- `type_name`: 实体类型（可选）
- `where`: 过滤条件字典
- `graph_path`: 图文件路径

**返回：** 实体列表

#### list_entities(type_name, graph_path)

列出实体。

**参数：**
- `type_name`: 实体类型（可选）
- `graph_path`: 图文件路径

**返回：** 实体列表

#### update_entity(entity_id, properties, graph_path)

更新实体属性。

**参数：**
- `entity_id`: 实体 ID
- `properties`: 要更新的属性字典
- `graph_path`: 图文件路径

**返回：** 更新后的实体字典或 None

#### delete_entity(entity_id, graph_path)

删除实体。

**参数：**
- `entity_id`: 实体 ID
- `graph_path`: 图文件路径

**返回：** 布尔值（是否成功）

#### create_relation(from_id, rel_type, to_id, properties, graph_path)

创建关系。

**参数：**
- `from_id`: 源实体 ID
- `rel_type`: 关系类型
- `to_id`: 目标实体 ID
- `properties`: 关系属性字典
- `graph_path`: 图文件路径

**返回：** 创建的关系记录字典

#### get_related(entity_id, rel_type, graph_path, direction='outgoing')

获取关联实体。

**参数：**
- `entity_id`: 实体 ID
- `rel_type`: 关系类型（可选）
- `graph_path`: 图文件路径
- `direction`: 关系方向（'outgoing' | 'incoming' | 'both'）

**返回：** 关联实体列表

#### validate_graph(graph_path, schema_path)

验证图结构。

**参数：**
- `graph_path`: 图文件路径
- `schema_path`: schema 文件路径

**返回：** 错误列表（空列表表示验证通过）

#### load_graph(graph_path)

加载图数据。

**参数：**
- `graph_path`: 图文件路径

**返回：** (entities, relations) 元组
