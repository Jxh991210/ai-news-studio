#!/usr/bin/env python3
"""
AI News Studio 知识图谱可视化工具
运行后会生成可视化的知识图谱 HTML 文件
"""

import json
import sys
from pathlib import Path
import networkx as nx
from pyvis.network import Network
import yaml


class OntologyVisualizer:
    """知识图谱可视化器"""

    def __init__(self, graph_path="memory/ontology/graph.jsonl", schema_path="memory/ontology/schema.yaml"):
        self.graph_path = graph_path
        self.schema_path = schema_path
        self.G = nx.DiGraph()
        self.load_schema()
        self.load_graph()

    def load_schema(self):
        """加载 schema 信息"""
        if not Path(self.schema_path).exists():
            print("警告: schema 文件不存在")
            return

        with open(self.schema_path, "r", encoding="utf-8") as f:
            self.schema = yaml.safe_load(f)
        print("✅ Schema 加载成功")
        print(f"  实体类型: {list(self.schema.get('types', {}).keys())}")
        print(f"  关系类型: {list(self.schema.get('relations', {}).keys())}")

    def load_graph(self):
        """加载图数据"""
        if not Path(self.graph_path).exists():
            print("警告: 图文件不存在")
            return

        with open(self.graph_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    self.process_record(record)
                except Exception as e:
                    print(f"警告: 解析记录失败 - {e}")
                    continue

        print(f"✅ 图数据加载成功")
        print(f"  实体数量: {self.G.number_of_nodes()}")
        print(f"  关系数量: {self.G.number_of_edges()}")

    def process_record(self, record):
        """处理图记录"""
        op = record.get("op")

        if op == "create":
            self.create_entity(record["entity"])
        elif op == "update":
            self.update_entity(record["id"], record.get("properties", {}))
        elif op == "delete":
            self.delete_entity(record["id"])
        elif op == "relate":
            self.create_relation(record["from"], record["rel"], record["to"], record.get("properties", {}))
        elif op == "unrelate":
            self.delete_relation(record["from"], record["rel"], record["to"])

    def create_entity(self, entity):
        """创建实体节点"""
        entity_id = entity["id"]
        entity_type = entity["type"]

        # 节点属性
        properties = entity.get("properties", {})
        label = properties.get("name", properties.get("title", entity_type))
        properties_str = " | ".join([f"{k}: {v}" for k, v in properties.items()])

        # 节点颜色根据类型
        color = self.get_entity_color(entity_type)

        self.G.add_node(entity_id,
                      label=label,
                      type=entity_type,
                      properties=properties_str,
                      color=color,
                      font={"color": "white"})

    def update_entity(self, entity_id, properties):
        """更新实体属性"""
        if entity_id in self.G.nodes:
            self.G.nodes[entity_id]["properties"] = " | ".join([f"{k}: {v}" for k, v in properties.items()])

    def delete_entity(self, entity_id):
        """删除实体"""
        if entity_id in self.G.nodes:
            self.G.remove_node(entity_id)

    def create_relation(self, from_id, rel_type, to_id, properties):
        """创建关系"""
        if from_id in self.G.nodes and to_id in self.G.nodes:
            self.G.add_edge(from_id, to_id,
                          rel=rel_type,
                          properties=properties,
                          title=rel_type)

    def delete_relation(self, from_id, rel_type, to_id):
        """删除关系"""
        if self.G.has_edge(from_id, to_id):
            self.G.remove_edge(from_id, to_id)

    def get_entity_color(self, entity_type):
        """根据实体类型获取颜色"""
        color_map = {
            "PythonModule": "#3498db",       # 蓝色 - 代码模块
            "PythonEntity": "#2ecc71",      # 绿色 - 代码实体
            "Document": "#9b59b6",          # 紫色 - 文档
            "Task": "#e74c3c",              # 红色 - 任务（更明显）
            "Hotspot": "#e74c3c",           # 红色 - 热点
            "Script": "#e67e22",            # 橙色 - 口播文案
            "Audio": "#1abc9c",             # 蓝绿色 - 音频
            "Video": "#34495e",             # 深蓝色 - 视频
            "Config": "#bdc3c7",            # 灰色 - 配置
            "DevelopmentEvent": "#f39c12",  # 橙色 - 开发事件
            "CodeChange": "#d35400",        # 深橙色 - 代码变更
            "GitCommit": "#c0392b",         # 深红 - Git 提交
            "TestResult": "#27ae60"         # 深绿 - 测试结果
        }

        return color_map.get(entity_type, "#95a5a6")  # 默认灰色

    def get_relation_color(self, rel_type):
        """根据关系类型获取颜色"""
        color_map = {
            "imports": "#2980b9",
            "contains": "#27ae60",
            "modifies": "#f39c12",
            "updates": "#3498db",
            "generates": "#e74c3c",
            "uses": "#9b59b6",
            "causes": "#e67e22",
            "includes": "#16a085",
            "affects": "#34495e",
            "tests": "#2c3e50",
            "commits": "#f1c40f"
        }

        return color_map.get(rel_type, "#95a5a6")  # 默认灰色

    def visualize(self, output_file="ontology_visualization.html", physics=True):
        """生成可视化"""
        print(f"🔄 正在生成可视化...")

        # 创建网络
        net = Network(
            height="1000px",
            width="100%",
            bgcolor="#ffffff",
            font_color="#333333",
            directed=True
        )

        # 添加节点和边
        for node_id, node_attrs in self.G.nodes(data=True):
            net.add_node(
                node_id,
                label=node_attrs["label"],
                title=f"<strong>{node_attrs['type']}</strong><br>{node_attrs['properties']}",
                color=node_attrs["color"],
                size=15 if node_attrs.get("type") in ["PythonModule", "PythonEntity"] else 20,
                shape="box" if node_attrs.get("type") in ["PythonModule", "PythonEntity"] else "ellipse"
            )

        for from_node, to_node, edge_attrs in self.G.edges(data=True):
            rel_type = edge_attrs.get("rel", "unknown")
            net.add_edge(
                from_node,
                to_node,
                title=rel_type,
                label=rel_type,
                color=self.get_relation_color(rel_type),
                width=2,
                arrowStrikethrough=False
            )

        # 设置物理引擎
        if physics:
            net.toggle_physics(True)
        else:
            net.toggle_physics(False)

        # 生成 HTML 文件
        net.write_html(output_file)
        print(f"✅ 可视化完成!")
        print(f"📄 输出文件: {output_file}")
        print(f"🌐 在浏览器中打开查看知识图谱")

    def print_statistics(self):
        """打印图统计信息"""
        print("\n📊 图统计信息:")
        print(f"  节点数量: {self.G.number_of_nodes()}")
        print(f"  边数量: {self.G.number_of_edges()}")
        print(f"  平均度: {sum(dict(self.G.degree()).values()) / self.G.number_of_nodes():.2f}")

        # 按类型统计
        type_counts = {}
        for node_id, attrs in self.G.nodes(data=True):
            entity_type = attrs.get("type", "unknown")
            type_counts[entity_type] = type_counts.get(entity_type, 0) + 1

        print("\n📈 实体类型分布:")
        for entity_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {entity_type}: {count}")

        # 按关系类型统计
        rel_counts = {}
        for from_node, to_node, attrs in self.G.edges(data=True):
            rel_type = attrs.get("rel", "unknown")
            rel_counts[rel_type] = rel_counts.get(rel_type, 0) + 1

        print("\n🔗 关系类型分布:")
        for rel_type, count in sorted(rel_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {rel_type}: {count}")


def main():
    """主函数"""
    print("🎨 AI News Studio 知识图谱可视化工具")
    print("=" * 50)

    # 检查文件是否存在
    if not Path("memory/ontology/graph.jsonl").exists():
        print("❌ 错误: 未找到知识图谱数据文件 (memory/ontology/graph.jsonl)")
        print("请先确保 ontology 系统已正常运行并生成了数据")
        sys.exit(1)

    # 检查依赖
    try:
        import networkx
        import pyvis
    except ImportError:
        print("❌ 错误: 缺少依赖包")
        print("请运行: pip install networkx pyvis pyyaml")
        sys.exit(1)

    # 创建可视化器
    viz = OntologyVisualizer()

    if viz.G.number_of_nodes() == 0:
        print("⚠️ 警告: 知识图谱为空")
        print("请先使用 ontology 系统创建一些实体和关系")
        sys.exit(1)

    # 打印统计信息
    viz.print_statistics()

    # 生成可视化
    output_file = "ontology_visualization.html"
    viz.visualize(output_file)

    print("\n🎉 可视化成功!")
    print(f"在浏览器中打开: {output_file}")


if __name__ == "__main__":
    main()
