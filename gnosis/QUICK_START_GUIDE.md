# JynHepta v3.1 快速启动指南 🚀

## 当前状态

✅ **本地 ETL**: 已完成（3,061 个患者，70 MB 数据）
✅ **远程环境**: 已准备就绪（F盘，所有脚本已上传）
🔄 **模型下载**: 后台运行中
⏳ **待执行**: 批量推理

---

## 一键执行命令

### 1️⃣ 检查模型下载状态

```bash
ssh Administrator@192.168.31.196 'wsl ls -lh /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ 2>&1'
```

**预期输出**: 显示模型文件列表（如果已下载完成）

---

### 2️⃣ 如果模型未完成，手动下载

```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 download_model_f.py"'
```

**预计时间**: 30-60 分钟（取决于网络速度）

---

### 3️⃣ 执行推理（模型准备好后）

#### 方式A: 前台运行（可实时查看进度）

```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 remote_runner.py"'
```

#### 方式B: 后台运行（推荐）

```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && nohup python3 remote_runner.py > inference.log 2>&1 &"'
```

**预计时间**: 2-4 小时（3,061 个患者）

---

### 4️⃣ 监控推理进度

```bash
# 实时查看日志
ssh Administrator@192.168.31.196 'wsl tail -f /mnt/f/gnosis_project/inference.log'

# 按 Ctrl+C 退出查看
```

**关键进度标记**:
- `✅ vLLM 导入成功` - 环境检查通过
- `🚀 初始化 vLLM 模型...` - 模型加载中
- `✅ 模型初始化成功！` - 模型就绪
- `处理批次 X/Y` - 推理进行中
- `✅ 推理完成！` - 全部完成

---

### 5️⃣ 下载结果到本地

```bash
# 列出输出文件
ssh Administrator@192.168.31.196 'wsl ls -lh /mnt/f/gnosis_project/output/'

# 下载结果（替换文件名为实际文件）
ssh Administrator@192.168.31.196 'wsl cat /mnt/f/gnosis_project/output/final_graph_triples_*.json' > ./output/final_graph_triples.json
```

---

## 环境测试

如果遇到问题，可以先运行环境测试脚本：

```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && python3 /mnt/f/gnosis_project/test_remote_setup.py"'
```

**检查项**:
- ✅ Python 版本
- ✅ vllm 是否安装
- ✅ GPU 是否可用
- ✅ 数据文件是否存在
- ✅ 目录结构是否正确

---

## 常见问题

### Q1: 如何停止推理？

```bash
# 查找进程
ssh Administrator@192.168.31.196 'wsl -e bash -c "ps aux | grep remote_runner"'

# 停止进程（替换 PID）
ssh Administrator@192.168.31.196 'wsl kill <PID>'
```

### Q2: GPU 内存不足怎么办？

编辑 `remote_runner.py`，降低参数：

```python
VLLM_CONFIG["gpu_memory_utilization"] = 0.7  # 从 0.9 降到 0.7
```

然后重新上传：

```bash
cat remote_runner.py | ssh Administrator@192.168.31.196 'wsl -e bash -c "cat > /mnt/f/gnosis_project/remote_runner.py"'
```

### Q3: 如何调整批次大小？

编辑 `remote_runner.py`：

```python
batch_size=8  # 从 16 降到 8
```

---

## 推理完成后

结果文件格式示例：

```json
[
  {
    "custom_id": "J66252",
    "triples": [
      {
        "head": "甲状腺癌根治术",
        "head_type": "PROCEDURE",
        "relation": "USES",
        "tail": "超声刀",
        "tail_type": "MATERIAL"
      }
    ],
    "triple_count": 42
  }
]
```

### 下一步：知识图谱构建

使用推理结果构建 Neo4j 知识图谱（后续步骤）。

---

## 支持

如遇到问题，请检查：
1. `DEPLOYMENT_STATUS.md` - 完整部署状态
2. `/mnt/f/gnosis_project/inference.log` - 推理日志
3. `/mnt/f/gnosis_project/download_model.log` - 下载日志

**文档版本**: 1.0
**最后更新**: 2025-12-19
