# JynHepta 部署指南

**版本**: v4.0.2
**适用产品环境**: Linux, Docker, Kubernetes
**文档日期**: 2025-01-20

---

## 📋 目录

1. [系统要求](#系统要求)
2. [环境准备](#环境准备)
3. [Docker部署](#docker部署)
4. [Kubernetes部署](#kubernetes部署)
5. [手动部署](#手动部署)
6. [配置说明](#配置说明)
7. [监控与维护](#监控与维护)
8. [故障排查](#故障排查)

---

## 系统要求

### 最低配置

| 组件 | 配置要求 | 说明 |
|------|----------|------|
| **CPU** | 4核心 | 推荐8核心 |
| **内存** | 8GB | 推荐16GB (MedGemma需要) |
| **磁盘** | 50GB | 推荐100GB (数据和日志) |
| **网络** | 1Gbps | 内部服务通信 |
| **操作系统** | Ubuntu 20.04+ / CentOS 8+ | 推荐Ubuntu 22.04 |

### 软件依赖

- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **Kubernetes**: 1.24+ (可选)
- **Python**: 3.9+ (手动部署)
- **PostgreSQL**: 13+ (生产环境推荐)
- **Neo4j**: 5.14+

### 外部服务

| 服务 | 用途 | 备注 |
|------|------|------|
| **MedGemma** | LLM推理 | http://192.168.31.196:11434 |
| **Redis** | 缓存 | 3.0+ |
| **Neo4j** | 知识图谱 | Bolt协议 |

---

## 环境准备

### 1. 安装Docker和Docker Compose

**Ubuntu/Debian:**

```bash
# 更新系统
sudo apt-get update
sudo apt-get upgrade -y

# 安装Docker
curl -fsSL https://get.docker.com | sh

# 添加用户到docker组
sudo usermod -aG docker $USER
newgrp docker

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 验证安装
docker --version
docker-compose --version
```

**CentOS/RHEL:**

```bash
# 安装Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker

# 添加用户到docker组
sudo usermod -aG docker $USER

# 安装Docker Compose
sudo yum install -y docker-compose-plugin

# 验证安装
docker --version
docker compose version
```

### 2. 安装依赖工具

```bash
# 安装常用工具
sudo apt-get install -y \
    git \
    curl \
    wget \
    htop \
    rsync \
    unzip

# 安装监控工具
sudo apt-get install -y \
    prometheus \
    grafana \
    node-exporter
```

### 3. 配置系统参数

```bash
# 增加文件描述符限制 (针对Neo4j)
echo "* soft nofile 40000" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 40000" | sudo tee -a /etc/security/limits.conf

# 配置内核参数
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p

# 配置防火墙
sudo ufw allow 8000/tcp  # API
sudo ufw allow 8080/tcp  # Frontend
sudo ufw allow 7474/tcp  # Neo4j Browser
sudo ufw allow 7687/tcp  # Neo4j Bolt
sudo ufw allow 6379/tcp  # Redis
```

---

## Docker部署

### 快速部署

```bash
# 1. 克隆仓库
git clone <repository-url>
cd JynHepta

# 2. 配置环境
cp .env.example .env
# 编辑.env文件，配置MedGemma、Neo4j密码等

# 3. 一键部署
./scripts/install.sh

# 或者手动安装: docker-compose -f scripts/docker/docker-compose.yml up -d

# 4. 验证部署
docker-compose -f scripts/docker/docker-compose.yml ps
```

### 验证服务

```bash
# 检查容器状态
docker ps

# 查看日志
docker-compose -f scripts/docker/docker-compose.yml logs -f

# 健康检查
curl http://localhost:8000/api/v1/health

# 访问服务
# 前端: http://your-server:8080
# API文档: http://your-server:8000/docs
```

### 配置HTTPS (生产环境)

```bash
# 使用Let's Encrypt
docker run -it --rm \
  -p 80:80 \
  -p 443:443 \
  -v /etc/letsencrypt:/etc/letsencrypt \
  certbot/certbot certonly --standalone \
  -d your-domain.com

# 更新docker-compose.yml，添加SSL配置
# 修改scripts/docker/nginx.conf
```

---

## Kubernetes部署

### 1. 准备Kubernetes集群

```bash
# 确保kubectl已配置
kubectl cluster-info

# 创建命名空间
kubectl create namespace jynhepta
```

### 2. 配置ConfigMap和Secret

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: jynhepta-config
  namespace: jynhepta
data:
  APP_ENV: "production"
  APP_DEBUG: "false"
  REDIS_HOST: "redis-service"
  REDIS_PORT: "6379"
  NEO4J_URI: "bolt://neo4j-service:7687"

---
# k8s/secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: jynhepta-secret
  namespace: jynhepta
type: Opaque
data:
  SECRET_KEY: <base64-encoded-secret>
  NEO4J_PASSWORD: <base64-encoded-password>
  MEDGEMMA_API_KEY: <base64-encoded-api-key>
```

### 3. 部署应用

```bash
# 应用配置
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml

# 部署服务
kubectl apply -f k8s/redis-deployment.yaml
kubectl apply -f k8s/neo4j-deployment.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml

# 部署负载均衡
kubectl apply -f k8s/ingress.yaml
```

### 4. 验证部署

```bash
# 检查Pod状态
kubectl get pods -n jynhepta

# 检查服务
kubectl get svc -n jynhepta

# 查看日志
kubectl logs -f deployment/jynhepta-backend -n jynhepta
```

---

## 手动部署

### 1. 准备Python环境

```bash
# 安装Python 3.9
sudo apt-get install python3.9 python3.9-venv python3.9-dev

# 创建虚拟环境
python3.9 -m venv /opt/jynhepta/venv
source /opt/jynhepta/venv/bin/activate

# 安装依赖
pip install --upgrade pip setuptools wheel
pip install -r requirements/production.txt
```

### 2. 安装Neo4j

```bash
# 添加Neo4j仓库
wget -O - https://debian.neo4j.com/neotechnology.gpg.key | sudo apt-key add -
echo 'deb https://debian.neo4j.com stable 5' | sudo tee -a /etc/apt/sources.list.d/neo4j.list

# 安装Neo4j
sudo apt-get update
sudo apt-get install neo4j

# 配置Neo4j
sudo nano /etc/neo4j/neo4j.conf
# 修改: dbms.default_listen_address=0.0.0.0

# 启动服务
sudo systemctl enable neo4j
sudo systemctl start neo4j

# 设置初始密码
cypher-shell -u neo4j -p neo4j
# ALTER USER neo4j SET PASSWORD 'your_new_password';
```

### 3. 安装Redis

```bash
# Ubuntu
sudo apt-get install redis-server

# 配置Redis
sudo nano /etc/redis/redis.conf
# 修改: requirepass your_password

# 启动服务
sudo systemctl enable redis-server
sudo systemctl start redis-server
```

### 4. 配置应用

```bash
# 创建应用目录
sudo mkdir -p /opt/jynhepta/{app,logs,data,output}

# 复制代码
sudo cp -r backend /opt/jynhepta/app/
sudo cp -r configs /opt/jynhepta/app/

# 权限设置
sudo chown -R www-data:www-data /opt/jynhepta
sudo chmod -R 755 /opt/jynhepta
```

### 5. 配置Systemd服务

```bash
# 创建服务文件
sudo tee /etc/systemd/system/jynhepta.service > /dev/null <<EOF
[Unit]
Description=JynHepta Medical AI System
After=network.target neo4j.service redis.service

[Service]
Type=exec
User=www-data
Group=www-data
WorkingDirectory=/opt/jynhepta/app
Environment=PATH=/opt/jynhepta/venv/bin
Environment=APP_ENV=production
ExecStart=/opt/jynhepta/venv/bin/uvicorn \
    backend.jynhepta.jynhepta_api:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# 启动服务
sudo systemctl daemon-reload
sudo systemctl enable jynhepta
sudo systemctl start jynhepta
```

### 6. 配置Nginx

```bash
# 创建Nginx配置
sudo tee /etc/nginx/sites-available/jynhepta > /dev/null <<EOF
server {
    listen 80;
    server_name your-domain.com;

    location / {
        root /opt/jynhepta/frontend;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}
EOF

# 启用站点
sudo ln -s /etc/nginx/sites-available/jynhepta /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 配置说明

### 环境变量 (.env 文件)

```bash
# 核心应用配置
APP_ENV=production
APP_DEBUG=false
APP_PORT=8000

# 数据库
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_secure_password

# Redis缓存
REDIS_HOST=localhost
REDIS_PORT=6379

# MedGemma LLM
MEDGEMMA_ENDPOINT=http://192.168.31.196:11434/v1
MEDGEMMA_MODEL=alibayram/medgemma:27b

# 性能调优
MAX_WORKERS=4
BATCH_SIZE=20
REQUEST_TIMEOUT=300

# 安全配置
SECRET_KEY=your_very_secret_key_here
CORS_ORIGINS=http://your-domain.com
ALLOWED_HOSTS=your-domain.com,localhost

# 日志
LOG_LEVEL=INFO
LOG_PATH=/opt/jynhepta/logs
```

### 性能调优

```bash
# 应用程序
MAX_WORKERS=$(( $(nproc) * 2 + 1 ))  # CPU核心数*2+1
BATCH_SIZE=20
SEMANTIC_MATCH_THRESHOLD=0.35

# 数据库 (Neo4j)
# /etc/neo4j/neo4j.conf
dbms.memory.heap.initial_size=2g
dbms.memory.heap.max_size=4g
dbms.memory.pagecache.size=2g

# Redis
# /etc/redis/redis.conf
maxmemory 512mb
maxmemory-policy allkeys-lru
```

### 安全配置

#### 1. 配置防火墙

```bash
# 只允许必要端口
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 8000/tcp  # API (内部)
sudo ufw enable
```

#### 2. 配置SSL/TLS

```bash
# 使用Let's Encrypt
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo systemctl enable certbot.timer
```

#### 3. 安全加固

```bash
# 禁用root SSH登录
sudo sed -i 's/#PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config
sudo systemctl restart sshd

# 配置fail2ban
sudo apt-get install fail2ban
sudo systemctl enable fail2ban
```

---

## 监控与维护

### 1. 日志监控

```bash
# 应用日志
tail -f /opt/jynhepta/logs/app.log
tail -f /opt/jynhepta/logs/error.log

# 系统日志
sudo tail -f /var/log/syslog

# Nginx日志
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### 2. 性能监控

```bash
# 系统资源
htop
df -h
free -h

# Docker监控
docker stats
docker system df

# 网络连接
netstat -tuln
ss -tuln
```

### 3. 数据库维护

```bash
# Neo4j维护
cypher-shell -u neo4j -p your_password "CALL dbms.checkpoint()"
cypher-shell -u neo4j -p your_password "CALL db.size()"

# Redis维护
redis-cli info memory
redis-cli info stats
redis-cli bgsave

# 清理缓存
redis-cli flushall  # 谨慎使用！
```

### 4. 备份策略

#### 数据备份

```bash
#!/bin/bash
# /opt/jynhepta/scripts/backup.sh

BACKUP_DIR="/opt/jynhepta/backups/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR

# Neo4j备份
cypher-shell -u neo4j -p $NEO4J_PASSWORD \
  "CALL apoc.export.graphml.all('$BACKUP_DIR/knowledge_graph.graphml', {})"

# Redis备份
redis-cli bgsave
cp /var/lib/redis/dump.rdb $BACKUP_DIR/redis.rdb

# 应用数据备份
tar -czf $BACKUP_DIR/app_data.tar.gz /opt/jynhepta/data/

# 保留最近7天的备份
find /opt/jynhepta/backups/ -type d -mtime +7 -exec rm -rf {} \;

# 上传到S3 (可选)
aws s3 cp $BACKUP_DIR s3://your-bucket/backups/ --recursive
```

#### 配置备份脚本

```bash
# 添加到crontab
crontab -e

# 每天凌晨2点备份
0 2 * * * /opt/jynhepta/scripts/backup.sh
```

---

## 故障排查

### 常见问题

#### 1. Docker容器无法启动

```bash
# 查看错误日志
docker logs jynhepta-backend

# 常见原因: 端口占用
sudo netstat -tuln | grep :8000

# 解决方案: 停止占用进程或修改端口
```

#### 2. Neo4j连接失败

```bash
# 检查Neo4j状态
sudo systemctl status neo4j

# 检查端口
ss -tuln | grep 7687

# 检查防火墙
sudo ufw status

# 测试连接
cypher-shell -u neo4j -p your_password "RETURN 1"
```

#### 3. MedGemma连接超时

```bash
# 测试连接
curl -s http://192.168.31.196:11434/api/tags | grep medgemma

# 检查网络连通性
ping 192.168.31.196

# 更新.env文件中的MEDGEMMA_ENDPOINT
```

#### 4. 内存不足

```bash
# 查看内存使用
free -h

# 检查Neo4j内存配置
ps aux | grep neo4j

# 减少BATCH_SIZE
# edit .env: BATCH_SIZE=10
```

#### 5. 分析任务失败

```bash
# 查看详细日志
tail -f /opt/jynhepta/logs/error.log

# 验证患者数据
ls -la /path/to/db_normalized/J66252/

# 重新重启服务
sudo systemctl restart jynhepta
```

### 紧急恢复

#### 服务无法访问

```bash
# 1. 检查所有服务状态
sudo systemctl status neo4j redis nginx jynhepta

# 2. 重启服务
sudo systemctl restart neo4j redis nginx jynhepta

# 3. 检查日志
sudo journalctl -u jynhepta -f
```

#### 数据损坏

```bash
# 1. 停止服务
sudo systemctl stop jynhepta

# 2. 从备份恢复Neo4j
sudo rm -rf /var/lib/neo4j/data/databases/neo4j/
sudo neo4j-admin load --from=/opt/jynhepta/backups/neo4j.backup --database=neo4j --force

# 3. 重启服务
sudo systemctl start neo4j
sudo systemctl start jynhepta
```

---

## 生产环境最佳实践

### 1. 高可用部署

- 使用负载均衡器 (Nginx/HAProxy)
- 部署多个后端实例
- Neo4j集群模式 (因果集群)
- Redis Sentinel

### 2. 监控告警

```yaml
# prometheus.yml 配置示例
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'jynhepta'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: /metrics
```

### 3. 日志管理

```bash
# 日志轮转
sudo logrotate /etc/logrotate.d/jynhepta

# /etc/logrotate.d/jynhepta
/opt/jynhepta/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 640 www-data www-data
}
```

### 4. 性能优化清单

- [ ] 配置Gunicorn worker数量 (CPU*2+1)
- [ ] 启用Redis缓存
- [ ] Neo4j索引优化
- [ ] 启用Nginx缓存
- [ ] 静态文件CDN加速
- [ ] 数据库连接池配置
- [ ] 异步任务处理 (Celery)

### 5. 安全加固清单

- [ ] 配置HTTPS/SSL证书
- [ ] API密钥管理 (定期轮换)
- [ ] 数据库访问白名单
- [ ] 启用fail2ban
- [ ] SSH密钥认证 (禁用密码)
- [ ] 定期安全扫描
- [ ] 敏感数据加密

---

## 部署清单

### 预部署检查

- [ ] 系统资源满足最低要求
- [ ] Docker/Docker Compose已安装
- [ ] 外部服务 (MedGemma, Neo4j, Redis) 可用
- [ ] 已配置域名和SSL证书
- [ ] 已创建备份策略

### 部署步骤

- [ ] 拉取代码并checkout到发布版本
- [ ] 配置环境变量 (.env)
- [ ] 构建Docker镜像
- [ ] 启动服务并验证
- [ ] 配置监控告警
- [ ] 配置日志收集
- [ ] 执行冒烟测试

### 部署后验证

- [ ] 所有容器运行正常
- [ ] 健康检查接口返回正常
- [ ] API文档可访问
- [ ] 前端页面可访问
- [ ] 测试患者分析成功
- [ ] 性能指标符合预期

---

## 联系支持

### 内部技术支持

- **系统问题**: ops-team@your-org.com
- **应用问题**: dev-team@your-org.com
- **紧急情况**: +86-xxx-xxxx-xxxx

### 外部资源

- **Neo4j文档**: https://neo4j.com/docs/
- **Docker文档**: https://docs.docker.com/
- **FastAPI文档**: https://fastapi.tiangolo.com/

---

## 附录

### 常用命令速查

```bash
# Docker
docker-compose -f scripts/docker/docker-compose.yml up -d
docker-compose logs -f
docker exec -it jynhepta-backend bash

# Neo4j
cypher-shell -u neo4j -p password
neo4j-admin backup --backup-dir=/backup --name=graph.backup

# Redis
redis-cli ping
redis-cli info memory

# System
df -h
free -h
top
htop
```

### 配置文件示例

见项目中的配置文件:
- `.env.example` - 环境变量模板
- `configs/` - 应用配置
- `docker-compose.yml` - Docker部署配置

---

**文档版本**: 1.0
**最后更新**: 2025-01-20
**维护者**: DevOps Team

