#!/usr/bin/env python3
"""
Ontology 知识图谱操作 CLI
用于龙虾式记忆系统的短期记忆管理
"""

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DEFAULT_GRAPH_PATH = "memory/ontology/graph.jsonl"
DEFAULT_SCHEMA_PATH = "memory/ontology/schema.yaml"


def resolve_safe_path(
    user_path: str,
    *,
    root: Optional[Path] = None,
    must_exist: bool = False,
    label: str = "path",
) -> Path:
    """在根目录内解析用户路径，拒绝遍历到外部"""
    if not user_path or not user_path.strip():
        raise SystemExit(f"Invalid {label}: empty path")

    safe_root = (root or Path.cwd()).resolve()
    candidate = Path(user_path).expanduser()
    if not candidate.is_absolute():
        candidate = safe_root / candidate

    try:
        resolved = candidate.resolve(strict=False)
    except OSError as exc:
        raise SystemExit(f"Invalid {label}: {exc}") from exc

    try:
        resolved.relative_to(safe_root)
    except ValueError:
        raise SystemExit(
            f"Invalid {label}: must stay within workspace root '{safe_root}'"
        )

    if must_exist and not resolved.exists():
        raise SystemExit(f"Invalid {label}: file not found '{resolved}'")

    return resolved


def generate_id(type_name: str) -> str:
    """为实体生成唯一 ID"""
    prefix = type_name.lower()[:4]
    suffix = uuid.uuid4().hex[:8]
    return f"{prefix}_{suffix}"


def load_graph(path: str) -> tuple[dict, list]:
    """从图文件加载实体和关系"""
    entities = {}
    relations = []

    graph_path = Path(path)
    if not graph_path.exists():
        return entities, relations

    with open(graph_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            op = record.get("op")

            if op == "create":
                entity = record["entity"]
                entities[entity["id"]] = entity
            elif op == "update":
                entity_id = record["id"]
                if entity_id in entities:
                    entities[entity_id]["properties"].update(record.get("properties", {}))
                    entities[entity_id]["updated"] = record.get("timestamp")
            elif op == "delete":
                entity_id = record["id"]
                entities.pop(entity_id, None)
            elif op == "relate":
                relations.append({
                    "from": record["from"],
                    "rel": record["rel"],
                    "to": record["to"],
                    "properties": record.get("properties", {})
                })
            elif op == "unrelate":
                relations = [r for r in relations
                           if not (r["from"] == record["from"]
                                  and r["rel"] == record["rel"]
                                  and r["to"] == record["to"])]

    return entities, relations


def append_op(path: str, record: dict):
    """向图文件追加操作"""
    graph_path = Path(path)
    graph_path.parent.mkdir(parents=True, exist_ok=True)

    with open(graph_path, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def create_entity(type_name: str, properties: dict, graph_path: str, entity_id: str = None) -> dict:
    """创建新实体"""
    entity_id = entity_id or generate_id(type_name)
    timestamp = datetime.now(timezone.utc).isoformat()

    entity = {
        "id": entity_id,
        "type": type_name,
        "properties": properties,
        "created": timestamp,
        "updated": timestamp
    }

    record = {"op": "create", "entity": entity, "timestamp": timestamp}
    append_op(graph_path, record)

    return entity


def get_entity(entity_id: str, graph_path: str) -> Optional[dict]:
    """根据 ID 获取实体（时间转换为本地时区显示）"""
    entities, _ = load_graph(graph_path)
    entity = entities.get(entity_id)
    if not entity:
        return None

    # 转换时间为本地时区
    local_entity = entity.copy()

    # 转换 created 时间
    if "created" in local_entity:
        utc_dt = datetime.fromisoformat(local_entity["created"].replace("Z", "+00:00"))
        local_dt = utc_dt.astimezone()
        local_entity["created"] = local_dt.isoformat()

    # 转换 updated 时间
    if "updated" in local_entity:
        utc_dt = datetime.fromisoformat(local_entity["updated"].replace("Z", "+00:00"))
        local_dt = utc_dt.astimezone()
        local_entity["updated"] = local_dt.isoformat()

    # 转换 properties 中的 timestamp（如 DevelopmentEvent 类型）
    if "properties" in local_entity and "timestamp" in local_entity["properties"]:
        try:
            ts_str = local_entity["properties"]["timestamp"]
            utc_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            local_dt = utc_dt.astimezone()
            local_entity["properties"]["timestamp"] = local_dt.isoformat()
        except Exception:
            pass

    return local_entity


def query_entities(type_name: str, where: dict, graph_path: str) -> list:
    """按类型和属性查询实体（时间转换为本地时区显示）"""
    entities, _ = load_graph(graph_path)
    results = []

    for entity in entities.values():
        if type_name and entity["type"] != type_name:
            continue

        match = True
        for key, value in where.items():
            if entity["properties"].get(key) != value:
                match = False
                break

        if match:
            # 转换时间为本地时区
            local_entity = entity.copy()

            # 转换 created 时间
            if "created" in local_entity:
                utc_dt = datetime.fromisoformat(local_entity["created"].replace("Z", "+00:00"))
                local_dt = utc_dt.astimezone()
                local_entity["created"] = local_dt.isoformat()

            # 转换 updated 时间
            if "updated" in local_entity:
                utc_dt = datetime.fromisoformat(local_entity["updated"].replace("Z", "+00:00"))
                local_dt = utc_dt.astimezone()
                local_entity["updated"] = local_dt.isoformat()

            # 转换 properties 中的 timestamp（如 DevelopmentEvent 类型）
            if "properties" in local_entity and "timestamp" in local_entity["properties"]:
                try:
                    ts_str = local_entity["properties"]["timestamp"]
                    utc_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    local_dt = utc_dt.astimezone()
                    local_entity["properties"]["timestamp"] = local_dt.isoformat()
                except Exception:
                    pass

            results.append(local_entity)

    return results


def list_entities(type_name: str, graph_path: str) -> list:
    """列出某类型的所有实体（时间转换为本地时区显示）"""
    entities, _ = load_graph(graph_path)

    # 转换时间为本地时区
    local_entities = []
    for entity in entities.values():
        if type_name and entity["type"] != type_name:
            continue

        # 复制实体以避免修改原数据
        local_entity = entity.copy()

        # 转换 created 时间
        if "created" in local_entity:
            utc_dt = datetime.fromisoformat(local_entity["created"].replace("Z", "+00:00"))
            local_dt = utc_dt.astimezone()
            local_entity["created"] = local_dt.isoformat()

        # 转换 updated 时间
        if "updated" in local_entity:
            utc_dt = datetime.fromisoformat(local_entity["updated"].replace("Z", "+00:00"))
            local_dt = utc_dt.astimezone()
            local_entity["updated"] = local_dt.isoformat()

        # 转换 properties 中的 timestamp（如 DevelopmentEvent 类型）
        if "properties" in local_entity and "timestamp" in local_entity["properties"]:
            try:
                ts_str = local_entity["properties"]["timestamp"]
                utc_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                local_dt = utc_dt.astimezone()
                local_entity["properties"]["timestamp"] = local_dt.isoformat()
            except Exception:
                pass

        local_entities.append(local_entity)

    return local_entities


def update_entity(entity_id: str, properties: dict, graph_path: str) -> Optional[dict]:
    """更新实体属性"""
    entities, _ = load_graph(graph_path)
    if entity_id not in entities:
        return None

    timestamp = datetime.now(timezone.utc).isoformat()
    record = {"op": "update", "id": entity_id, "properties": properties, "timestamp": timestamp}
    append_op(graph_path, record)

    entities[entity_id]["properties"].update(properties)
    entities[entity_id]["updated"] = timestamp
    return entities[entity_id]


def delete_entity(entity_id: str, graph_path: str) -> bool:
    """删除实体"""
    entities, _ = load_graph(graph_path)
    if entity_id not in entities:
        return False

    timestamp = datetime.now(timezone.utc).isoformat()
    record = {"op": "delete", "id": entity_id, "timestamp": timestamp}
    append_op(graph_path, record)
    return True


def create_relation(from_id: str, rel_type: str, to_id: str, properties: dict, graph_path: str):
    """创建实体间关系"""
    timestamp = datetime.now(timezone.utc).isoformat()
    record = {
        "op": "relate",
        "from": from_id,
        "rel": rel_type,
        "to": to_id,
        "properties": properties,
        "timestamp": timestamp
    }
    append_op(graph_path, record)
    return record


def get_related(entity_id: str, rel_type: str, graph_path: str, direction: str = "outgoing") -> list:
    """获取关联实体"""
    entities, relations = load_graph(graph_path)
    results = []

    for rel in relations:
        if direction == "outgoing" and rel["from"] == entity_id:
            if not rel_type or rel["rel"] == rel_type:
                if rel["to"] in entities:
                    results.append({
                        "relation": rel["rel"],
                        "entity": entities[rel["to"]]
                    })
        elif direction == "incoming" and rel["to"] == entity_id:
            if not rel_type or rel["rel"] == rel_type:
                if rel["from"] in entities:
                    results.append({
                        "relation": rel["rel"],
                        "entity": entities[rel["from"]]
                    })
        elif direction == "both":
            if rel["from"] == entity_id or rel["to"] == entity_id:
                if not rel_type or rel["rel"] == rel_type:
                    other_id = rel["to"] if rel["from"] == entity_id else rel["from"]
                    if other_id in entities:
                        results.append({
                            "relation": rel["rel"],
                            "direction": "outgoing" if rel["from"] == entity_id else "incoming",
                            "entity": entities[other_id]
                        })

    return results


def load_schema(schema_path: str) -> dict:
    """从 YAML 加载 schema（如果存在）"""
    schema = {}
    schema_file = Path(schema_path)
    if schema_file.exists():
        try:
            import yaml
            with open(schema_file) as f:
                schema = yaml.safe_load(f) or {}
        except ImportError:
            pass
    return schema


def validate_graph(graph_path: str, schema_path: str) -> list:
    """验证图是否符合 schema 约束"""
    entities, relations = load_graph(graph_path)
    errors = []

    schema = load_schema(schema_path)
    type_schemas = schema.get("types", {})
    relation_schemas = schema.get("relations", {})

    for entity_id, entity in entities.items():
        type_name = entity["type"]
        type_schema = type_schemas.get(type_name, {})

        required = type_schema.get("required", [])
        for prop in required:
            if prop not in entity["properties"]:
                errors.append(f"{entity_id}: 缺少必需属性 '{prop}'")

    return errors


def append_schema(schema_path: str, incoming: dict, *, root: Optional[Path] = None) -> dict:
    """追加/合并 schema 片段"""
    base = load_schema(schema_path)
    for key, value in (incoming or {}).items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            for k, v in value.items():
                base[key][k] = v
        elif key in base and isinstance(base[key], list) and isinstance(value, list):
            base[key] = base[key] + [v for v in value if v not in base[key]]
        else:
            base[key] = value

    safe_root = (root or Path.cwd()).resolve()
    schema_file = resolve_safe_path(schema_path, root=safe_root, label="schema path")
    schema_file.parent.mkdir(parents=True, exist_ok=True)

    try:
        import yaml
        with open(schema_file, "w") as f:
            yaml.safe_dump(base, f, sort_keys=False, allow_unicode=True)
    except ImportError:
        pass

    return base


def main():
    parser = argparse.ArgumentParser(description="龙虾式记忆系统 - 知识图谱操作")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 创建
    create_p = subparsers.add_parser("create", help="创建实体")
    create_p.add_argument("--type", "-t", required=True, help="实体类型")
    create_p.add_argument("--props", "-p", default="{}", help="属性 JSON")
    create_p.add_argument("--id", help="实体 ID（可选，自动生成）")
    create_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 获取
    get_p = subparsers.add_parser("get", help="根据 ID 获取实体")
    get_p.add_argument("--id", required=True, help="实体 ID")
    get_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 查询
    query_p = subparsers.add_parser("query", help="查询实体")
    query_p.add_argument("--type", "-t", help="实体类型")
    query_p.add_argument("--where", "-w", default="{}", help="过滤条件 JSON")
    query_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 列出
    list_p = subparsers.add_parser("list", help="列出实体")
    list_p.add_argument("--type", "-t", help="实体类型")
    list_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 更新
    update_p = subparsers.add_parser("update", help="更新实体")
    update_p.add_argument("--id", required=True, help="实体 ID")
    update_p.add_argument("--props", "-p", required=True, help="属性 JSON")
    update_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 删除
    delete_p = subparsers.add_parser("delete", help="删除实体")
    delete_p.add_argument("--id", required=True, help="实体 ID")
    delete_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 关联
    relate_p = subparsers.add_parser("relate", help="创建关系")
    relate_p.add_argument("--from", dest="from_id", required=True, help="源实体 ID")
    relate_p.add_argument("--rel", "-r", required=True, help="关系类型")
    relate_p.add_argument("--to", dest="to_id", required=True, help="目标实体 ID")
    relate_p.add_argument("--props", "-p", default="{}", help="关系属性 JSON")
    relate_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 关联查询
    related_p = subparsers.add_parser("related", help="获取关联实体")
    related_p.add_argument("--id", required=True, help="实体 ID")
    related_p.add_argument("--rel", "-r", help="关系类型过滤")
    related_p.add_argument("--dir", "-d", choices=["outgoing", "incoming", "both"], default="outgoing")
    related_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)

    # 验证
    validate_p = subparsers.add_parser("validate", help="验证图结构")
    validate_p.add_argument("--graph", "-g", default=DEFAULT_GRAPH_PATH)
    validate_p.add_argument("--schema", "-s", default=DEFAULT_SCHEMA_PATH)

    # Schema 追加
    schema_p = subparsers.add_parser("schema-append", help="追加/合并 schema 片段")
    schema_p.add_argument("--schema", "-s", default=DEFAULT_SCHEMA_PATH)
    schema_p.add_argument("--data", "-d", help="Schema 片段 JSON")
    schema_p.add_argument("--file", "-f", help="Schema 片段文件（YAML 或 JSON）")

    args = parser.parse_args()
    workspace_root = Path.cwd().resolve()

    if hasattr(args, "graph"):
        args.graph = str(
            resolve_safe_path(args.graph, root=workspace_root, label="graph path")
        )
    if hasattr(args, "schema"):
        args.schema = str(
            resolve_safe_path(args.schema, root=workspace_root, label="schema path")
        )
    if hasattr(args, "file") and args.file:
        args.file = str(
            resolve_safe_path(
                args.file, root=workspace_root, must_exist=True, label="schema file"
            )
        )

    if args.command == "create":
        props = json.loads(args.props)
        entity = create_entity(args.type, props, args.graph, args.id)
        print(json.dumps(entity, indent=2, ensure_ascii=False))

    elif args.command == "get":
        entity = get_entity(args.id, args.graph)
        if entity:
            print(json.dumps(entity, indent=2, ensure_ascii=False))
        else:
            print(f"Entity not found: {args.id}")

    elif args.command == "query":
        where = json.loads(args.where)
        results = query_entities(args.type, where, args.graph)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "list":
        results = list_entities(args.type, args.graph)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "update":
        props = json.loads(args.props)
        entity = update_entity(args.id, props, args.graph)
        if entity:
            print(json.dumps(entity, indent=2, ensure_ascii=False))
        else:
            print(f"Entity not found: {args.id}")

    elif args.command == "delete":
        if delete_entity(args.id, args.graph):
            print(f"Deleted: {args.id}")
        else:
            print(f"Entity not found: {args.id}")

    elif args.command == "relate":
        props = json.loads(args.props)
        rel = create_relation(args.from_id, args.rel, args.to_id, props, args.graph)
        print(json.dumps(rel, indent=2, ensure_ascii=False))

    elif args.command == "related":
        results = get_related(args.id, args.rel, args.graph, args.dir)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "validate":
        errors = validate_graph(args.graph, args.schema)
        if errors:
            print("验证错误:")
            for err in errors:
                print(f"  - {err}")
        else:
            print("✅ 图结构完全符合规范")

    elif args.command == "schema-append":
        if not args.data and not args.file:
            raise SystemExit("schema-append requires --data or --file")

        incoming = {}
        if args.data:
            incoming = json.loads(args.data)
        else:
            path = Path(args.file)
            if path.suffix.lower() == ".json":
                with open(path) as f:
                    incoming = json.load(f)
            else:
                try:
                    import yaml
                    with open(path) as f:
                        incoming = yaml.safe_load(f) or {}
                except ImportError:
                    pass

        merged = append_schema(args.schema, incoming, root=workspace_root)
        print(json.dumps(merged, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
