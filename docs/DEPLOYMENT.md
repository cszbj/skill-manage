# Docker 部署指南

## 快速开始

### 使用 Docker Compose（推荐）

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 停止服务并删除数据卷
docker-compose down -v
```

### 使用 Docker 构建和运行

```bash
# 构建镜像
docker build -t skill-runtime:latest .

# 运行后端容器
docker run -d \
  --name skill-runtime-backend \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/output:/app/output \
  -v $(pwd)/skills:/app/skills:ro \
  -e ANTHROPIC_API_KEY=your_key_here \
  skill-runtime:latest

# 查看日志
docker logs -f skill-runtime-backend

# 停止容器
docker stop skill-runtime-backend
docker rm skill-runtime-backend
```

## 环境变量配置

创建 `.env` 文件在项目根目录：

```bash
# LLM API Keys（选择一个配置）
ANTHROPIC_API_KEY=your_anthropic_key
OPENAI_API_KEY=your_openai_key
DEEPSEEK_API_KEY=your_deepseek_key
GLM_API_KEY=your_glm_key

# 其他配置
DATABASE_PATH=/app/data/skills.db
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

## 服务访问

启动后，可以通过以下地址访问服务：

- **前端**: http://localhost:5173
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/api/health

## 数据持久化

### 数据卷

Docker Compose 使用命名卷来持久化数据：

```bash
# 查看数据卷
docker volume ls

# 备份数据卷
docker run --rm -v skill-runtime_data:/data -v $(pwd):/backup \
  ubuntu tar czf /backup/skill-runtime-backup.tar.gz /data

# 恢复数据卷
docker run --rm -v skill-runtime_data:/data -v $(pwd):/backup \
  ubuntu tar xzf /backup/skill-runtime-backup.tar.gz -C /
```

### 本地目录挂载

也可以直接挂载本地目录：

```yaml
volumes:
  - ./data:/app/data
  - ./output:/app/output
```

## 生产部署

### 使用环境变量

```bash
# 设置环境变量
export ENVIRONMENT=production
export API_KEY=your_production_api_key

# 启动生产容器
docker run -d \
  --name skill-runtime-backend \
  -p 8000:8000 \
  --env-file .env \
  --restart unless-stopped \
  -v /opt/skill-runtime/data:/app/data \
  skill-runtime:latest
```

### 健康检查

容器内置健康检查，可以监控容器状态：

```bash
# 查看健康状态
docker inspect --format='{{.State.Health.Status}}' skill-runtime-backend

# 查看健康检查日志
docker inspect --format='{{json .State.Health}}' skill-runtime-backend | jq
```

### 日志管理

```bash
# 查看实时日志
docker logs -f skill-runtime-backend

# 限制日志大小
docker run --log-opt max-size=10m --log-opt max-file=3 skill-runtime:latest
```

## 性能优化

### 调整工作进程数

在 `docker-compose.yml` 中配置：

```yaml
backend:
  command: >
    python -m uvicorn app.api:api_app
    --host 0.0.0.0
    --port 8000
    --workers 4
    --worker-class uvicorn.workers.UvicornWorker
```

### 使用多阶段构建

Dockerfile 已经使用了多阶段构建，确保最终镜像最小化。

## 故障排除

### 容器无法启动

```bash
# 查看容器日志
docker logs skill-runtime-backend

# 进入容器调试
docker exec -it skill-runtime-backend bash

# 检查环境变量
docker exec skill-runtime-backend env | grep API
```

### 端口冲突

如果 8000 端口被占用，可以修改映射：

```yaml
ports:
  - "8080:8000"  # 映射到本地8080端口
```

### 权限问题

确保数据目录有正确的权限：

```bash
# 在容器中
chmod 777 /app/data

# 或在宿主机
chmod 777 ./data
```

## 清理

```bash
# 停止并删除所有容器
docker-compose down

# 删除所有镜像
docker rmi skill-runtime:latest

# 清理未使用的资源
docker system prune -a
```
