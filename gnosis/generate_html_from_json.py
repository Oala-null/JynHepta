#!/usr/bin/env python3
"""
从修复后的JSON生成HTML可视化文件
不依赖pyvis，直接生成vis.js代码
"""
import json

print("🎨 从修复后的JSON生成HTML...")

# 读取修复后的JSON
with open('output/knowledge_schema_FIXED.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"  节点数: {len(data['nodes'])}")
print(f"  边数: {len(data['edges'])}")

# 转换节点数据为vis.js格式
vis_nodes = []
for node in data['nodes']:
    vis_node = {
        'id': node['id'],
        'label': node['label'],  # ✅ 使用修复后的label
        'color': node['properties'].get('color', '#gray'),
        'shape': node['properties'].get('shape', 'dot'),
        'title': f"<b>{node['label']}</b><br>类型: {node['type']}",
        'font': {'color': '#000000'},
        'size': 20
    }
    vis_nodes.append(vis_node)

# 转换边数据为vis.js格式
vis_edges = []
for edge in data['edges']:
    vis_edge = {
        'from': edge['source'],
        'to': edge['target'],
        'label': edge['properties'].get('label', edge['relation']),
        'color': edge['properties'].get('color', '#gray'),
        'arrows': 'to',
        'dashes': edge['properties'].get('dashes', False),
        'title': f"{edge['source']} {edge['relation']} {edge['target']}"
    }
    vis_edges.append(vis_edge)

# 生成HTML文件
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Gnosis 知识图谱 - 患者J66252 (修复版)</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/dist/vis-network.min.css" rel="stylesheet" />
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
        }}
        #mynetwork {{
            width: 100%;
            height: 800px;
            border: 1px solid lightgray;
        }}
        .info {{
            margin-bottom: 20px;
            padding: 10px;
            background: #f0f0f0;
            border-radius: 5px;
        }}
    </style>
</head>
<body>
    <div class="info">
        <h2>🧠 Gnosis 医疗知识图谱</h2>
        <p><strong>患者ID</strong>: J66252</p>
        <p><strong>版本</strong>: v1.1 Label修复版</p>
        <p><strong>节点数</strong>: {len(vis_nodes)} | <strong>边数</strong>: {len(vis_edges)}</p>
        <p><strong>说明</strong>: 每个节点现在显示唯一的实体名称（不是类型名称）</p>
    </div>

    <div id="mynetwork"></div>

    <script type="text/javascript">
        // 节点数据
        var nodes = new vis.DataSet({json.dumps(vis_nodes, ensure_ascii=False, indent=8)});

        // 边数据
        var edges = new vis.DataSet({json.dumps(vis_edges, ensure_ascii=False, indent=8)});

        // 创建网络
        var container = document.getElementById('mynetwork');
        var data = {{
            nodes: nodes,
            edges: edges
        }};

        var options = {{
            physics: {{
                forceAtlas2Based: {{
                    gravitationalConstant: -50,
                    centralGravity: 0.01,
                    springLength: 200,
                    springConstant: 0.08
                }},
                maxVelocity: 50,
                solver: 'forceAtlas2Based',
                timestep: 0.35,
                stabilization: {{
                    enabled: true,
                    iterations: 1000
                }}
            }},
            interaction: {{
                hover: true,
                navigationButtons: true,
                keyboard: true,
                tooltipDelay: 100
            }}
        }};

        var network = new vis.Network(container, data, options);

        // 稳定化进度
        network.on("stabilizationProgress", function(params) {{
            console.log("稳定化进度: " + Math.round(params.iterations/params.total*100) + "%");
        }});

        network.once("stabilizationIterationsDone", function() {{
            console.log("✅ 图谱稳定化完成");
        }});

        console.log("✅ 知识图谱已加载");
        console.log("节点数:", nodes.length);
        console.log("边数:", edges.length);
    </script>
</body>
</html>
"""

# 保存HTML
output_path = 'output/j66252_knowledge_graph_FIXED.html'
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f"✅ HTML已生成: {output_path}")
print(f"\n请在浏览器打开:")
print(f"  file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/{output_path}")
print(f"\n或启动HTTP服务器:")
print(f"  cd output && python3 -m http.server 8080")
print(f"  http://localhost:8080/j66252_knowledge_graph_FIXED.html")
