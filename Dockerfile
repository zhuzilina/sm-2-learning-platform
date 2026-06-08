# ==========================================================
# Stage 1: 构建前端 (Node 20 Alpine)
# ==========================================================
FROM node:20-alpine AS frontend-builder

# 使用 npm 镜像加速
RUN npm config set registry https://registry.npmmirror.com

WORKDIR /build

COPY frontend-app/package.json frontend-app/package-lock.json* ./
RUN npm ci

COPY frontend-app/ .
RUN npm run build

# ==========================================================
# Stage 2: 运行后端 (Python 3.11.10 Slim)
# ==========================================================
FROM python:3.11.10-slim

# 使用 pip 镜像加速
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

WORKDIR /app

# 安装系统依赖（openpyxl 等不需要额外系统包，slim 已够用）
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制并安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# 复制后端代码
COPY app/ app/
COPY app.py .
COPY requirements.txt .

# 复制构建好的前端静态文件
COPY --from=frontend-builder /build/dist frontend-dist/

# 创建数据库目录
RUN mkdir -p instance

# 生产环境变量
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1

EXPOSE 5000

# 使用 gunicorn 作为生产 WSGI 服务器
CMD ["gunicorn", "app:create_app()", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-"]
