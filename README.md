# FastAPI Backend Template

基于 FastAPI + 异步 SQLAlchemy + PostgreSQL 的后端模板，自带认证模块（手机号+验证码登录、JWT、刷新令牌），可直接复制后按业务扩展。

## 技术栈

- **Python** 3.13+
- **FastAPI** — Web 框架
- **SQLAlchemy 2 (async)** + **asyncpg** — 异步 PostgreSQL
- **Pydantic / pydantic-settings** — 配置与校验
- **python-jose** — JWT；**passlib[bcrypt]** — 密码哈希
- **fastapi-pagination** — 统一分页（limit/offset）
- **uv** — 依赖与运行

## 前置要求

- 安装 [uv](https://docs.astral.sh/uv/)（推荐：`curl -LsSf https://astral.sh/uv/install.sh | sh`）
- 本地运行时需 **PostgreSQL 14+**（或使用下方 Docker Compose，无需本机安装）

## 项目结构

```
.
├── app/
│   ├── api/
│   │   ├── router.py           # /api：/ping + v1
│   │   ├── dependencies.py     # SessionDep, CurrentUser 等
│   │   └── v1/api.py           # /api/v1 路由注册
│   ├── core/
│   │   ├── config.py           # 环境变量配置
│   │   ├── security/           # JWT、get_current_user
│   │   ├── exceptions/         # AppError 及子类
│   │   ├── response.py        # 统一错误体
│   │   ├── pagination.py      # limit/offset 分页
│   │   └── params.py
│   ├── db/
│   │   ├── base.py            # Base, Mixins, BaseModel
│   │   ├── connection.py      # 引擎、get_db、init_db
│   │   ├── models/            # 共享模型（如 User）
│   │   └── repositories/base.py
│   └── modules/
│       └── auth/              # 认证
│           ├── routers.py
│           ├── services.py
│           ├── repositories.py
│           ├── models.py       # PhoneVerificationCode, RefreshToken
│           ├── schemas.py
│           └── dependencies.py
├── main.py
├── pyproject.toml
├── docker-compose.yml
├── Dockerfile
└── .env.example
```

- 所有业务接口前缀：`/api/v1`。探针：`GET /api/ping`（无 DB、无鉴权）。

## 快速开始

### 方式一：本地运行（本机 PostgreSQL）

1. **创建数据库与用户**（若尚未有）：

   ```bash
   # 示例：创建用户 app_user、数据库 app_db（按需修改）
   createdb app_db
   # 如使用 peer 认证，确保当前系统用户有权限；或使用 postgres 用户 + 密码
   ```

2. **复制环境变量并填写**：

   ```bash
   cp .env.example .env
   ```

   编辑 `.env`：**本地**需显式设置 `DATABASE_URL`（与上面创建的库一致），例如：

   ```env
   DATABASE_URL=postgresql+asyncpg://你的用户:你的密码@localhost:5432/app_db
   JWT_SECRET=请改为随机长字符串
   ```

3. **安装依赖并启动**：

   ```bash
   uv sync
   uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **自动建表**：开发时在 `.env` 中设置 `DEBUG=true`，应用启动时会执行 `create_all`。生产环境如需数据库版本管理，可自行选用 Alembic，见下方「数据库迁移（可选）」。

### 方式二：Docker Compose（PostgreSQL + 后端一起起）

**与本地区别**：不需要手写 `DATABASE_URL`。Compose 会用 `.env` 里的 `DB_PASSWORD` 自动拼出 backend 的 `DATABASE_URL`（连接至容器内 `postgres` 服务）。

1. 复制环境变量并设置密码：

   ```bash
   cp .env.example .env
   # 至少设置：DB_PASSWORD、JWT_SECRET
   ```

2. 启动：

   ```bash
   docker compose up --build
   ```

   - 后端：<http://localhost:8000>
   - API 文档：<http://localhost:8000/docs>（FastAPI 默认 Swagger）
   - Postgres：`localhost:5432`，用户 `app_user`，库 `app_db`，密码为 `.env` 中的 `DB_PASSWORD`。

## 环境变量

完整定义见 `app/core/config.py`。常用如下：

| 变量 | 说明 | 默认（示例） |
|------|------|----------------|
| `DATABASE_URL` | 异步 PostgreSQL 连接串；**本地必填**；Docker 下由 compose 覆盖 | `postgresql+asyncpg://user:pass@localhost:5432/app_db` |
| `DB_PASSWORD` | **仅 Docker Compose 使用**：Postgres 与 backend 的密码，compose 会拼进 `DATABASE_URL` | — |
| `JWT_SECRET` | JWT 签名密钥；**生产务必改为随机强密钥** | `change-me-in-production` |
| `ACCESS_TOKEN_EXPIRE_SECONDS` | Access token 有效期（秒） | 3600 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token 有效期（天） | 7 |
| `DEBUG` | 为 true 时启动自动建表、错误详情暴露；**生产必须 false** | false |
| `CORS_ORIGINS` | CORS 允许来源，逗号分隔；`*` 为允许全部；**生产建议写具体前端域名** | `*` |
| `DB_POOL_SIZE` | 连接池大小 | 5 |
| `DB_MAX_OVERFLOW` | 连接池最大溢出 | 10 |
| `DB_POOL_TIMEOUT` | 获取连接超时（秒） | 30 |
| `DB_POOL_RECYCLE` | 连接回收时间（秒） | 1800 |

## 认证接口（模板自带）

- `POST /api/v1/auth/phone/send-code` — 发送验证码
- `POST /api/v1/auth/phone/login` — 手机号 + 验证码登录/注册
- `POST /api/v1/auth/refresh` — 用 refresh_token 换新 access_token
- `POST /api/v1/auth/logout` — 登出（可选传 refresh_token 吊销）

需登录的接口在请求头加：`Authorization: Bearer <access_token>`。

**验证码说明**：模板将验证码写入数据库（表 `phone_verification_codes`），并做限流（1 分钟 1 次、每日 5 次）。**不会真正发送短信**；生产需在 `app/modules/auth/services.py` 的 `send_code` 中接入自己的短信/邮件通道，开发阶段可查库或日志获取验证码。

## 扩展新业务模块

1. 在 `app/modules/` 下新建目录，例如 `app/modules/example/`。
2. 至少包含：`__init__.py`、`routers.py`、`models.py`（若需新表）、`schemas.py`、按需 `repositories.py`、`dependencies.py`。
3. 在 `app/db/connection.py` 的 `_ensure_models_loaded()` 中增加：`from app.modules.example import models as _  # noqa: F401`，确保建表时加载新模型。
4. 在 `app/api/v1/api.py` 中：`from app.modules.example.routers import router as example_router`，然后 `api_router.include_router(example_router, prefix="/example", tags=["示例"])`（prefix/tags 按需修改）。

## 数据库迁移（可选）

本模板**未内置** Alembic。开发阶段依赖 `DEBUG=true` 时的 `create_all` 即可；若生产环境需要可追溯、可回滚的数据库变更，可自行引入 Alembic 并按项目配置。

完整步骤与异步配置可参考：[Alembic 数据库迁移完整指南](https://blog.mapin.net/posts/Alembic%20%E6%95%B0%E6%8D%AE%E5%BA%93%E8%BF%81%E7%A7%BB%E5%AE%8C%E6%95%B4%E6%8C%87%E5%8D%97)

## 常见问题

- **启动报错找不到配置 / KeyError**：确认已执行 `cp .env.example .env` 并填写必填项（本地填 `DATABASE_URL`，Docker 填 `DB_PASSWORD`、`JWT_SECRET`）。
- **数据库连接失败**：检查 PostgreSQL 已启动、端口 5432 可访问、`.env` 中 `DATABASE_URL` 用户/密码/库名正确；Docker 下确认 `docker compose up` 中 postgres 已 healthy。
- **端口 8000 被占用**：修改启动命令端口，例如 `uv run uvicorn main:app --reload --port 8001`，或修改 `docker-compose.yml` 中 `ports`。

## License

MIT，见 [LICENSE](LICENSE)。按需自定。
