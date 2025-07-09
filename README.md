# 智能电商系统 - 项目部署说明文档

本文档说明智能电商系统在Windows环境下的部署步骤。

## 1. 系统环境要求

### 1.1 系统环境

- **操作系统**：Windows 10/11
  


### 1.2 软件依赖

- Python 3.9+
- MySQL 5.7+
- pip（Python包管理器）

## 2. 开发环境部署

### 2.1 获取代码

```bash
cd ecommerce_system
```

### 2.2 创建并激活虚拟环境

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate
```

### 2.3 安装依赖包

```bash
# 安装所有依赖
pip install -r requirements.txt
```

### 2.4 数据库配置

#### 2.4.1 自动配置（推荐）

执行自动化配置脚本：

```bash
# 运行MySQL配置脚本
setup_mysql.bat
```

脚本将自动：
- 安装/更新项目依赖
- 初始化MySQL数据库
- 执行数据库迁移
- 提示创建超级用户
- 提示加载初始测试数据

#### 2.4.2 手动配置步骤

1. **配置数据库连接**

   编辑`ecommerce_system/settings.py`文件，配置数据库连接：

   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'ecommerce_db',
           'USER': 'root',
           'PASSWORD': '你的数据库密码',
           'HOST': 'localhost',
           'PORT': '3306',
       }
   }
   ```



2. **创建数据库**

   ```bash
   # 使用init_mysql_db.py创建数据库
   python init_mysql_db.py
   ```

   或手动在MySQL中创建：

   ```sql
   # 在MySQL中创建数据库
   mysql -u root -p
   CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   exit

   # 或者使用init_db.sql初始化数据库
   mysql -u root -p < init_db.sql
   ```

3. **执行数据库迁移**

   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **创建超级管理员账户**

   ```bash
   python manage.py createsuperuser
   ```

5. **初始化测试数据**

   ```bash
   python init_data.py
   ```

### 2.5 启动开发服务器

```bash
python manage.py runserver
```

开发服务器启动后，可通过以下地址访问：
- 前台网站：http://127.0.0.1:8000


## 3. 配置内网穿透(以ngrok为例)

由于支付宝等第三方支付系统需要回调通知，本地开发环境需要配置内网穿透以接收回调请求。

### 3.1 使用ngrok进行内网穿透

1. **下载并安装ngrok**
   
   从[ngrok官网](https://ngrok.com/download)下载Windows版本并安装。

2. **注册ngrok账号**
   
   在官网注册账号，获取授权令牌(authtoken)。

3. **配置ngrok授权**
   
   打开命令提示符，运行：
   ```bash
   ngrok config add-authtoken 你的授权令牌
   ```

4. **启动ngrok服务**
   
   ```bash
   ngrok http 8000
   ```
   
   启动后，ngrok会显示分配的临时域名，例如：`https://a1b2c3d4.ngrok-free.app`。

### 3.2 更新Django设置

当获取到ngrok临时域名后，需要更新Django设置以接受来自该域名的请求：

1. **手动更新设置**

   编辑`ecommerce_system/settings.py`文件，添加以下内容：

   ```python
   # 允许的主机
   ALLOWED_HOSTS = [
       'localhost',
       '127.0.0.1',
       'a1b2c3d4.ngrok-free.app',  # 替换为你的ngrok域名
       '.ngrok-free.app',
   ]

   # CSRF设置
   CSRF_TRUSTED_ORIGINS = [
       'https://a1b2c3d4.ngrok-free.app',  # 替换为你的ngrok域名
       'https://*.ngrok-free.app',
   ]
   ```

2. **使用自动更新脚本**

   或者运行自动更新脚本：
   ```bash
   python update_ngrok_config.py
   ```

3. **重启Django服务器**
   
   更新设置后，重启Django服务器使设置生效：
   ```bash
   python manage.py runserver
   ```

## 4. 配置支付宝支付

### 4.1 获取支付宝开发者账号

1. **注册支付宝开发者账号**
   
   访问[支付宝开放平台](https://open.alipay.com/)，注册开发者账号。
   
   > 注意：课程作业可使用沙箱环境，无需真实企业资质。

2. **创建沙箱应用**
   
   在开放平台控制台，选择"开发中心" → "沙箱应用"，创建新应用。

3. **获取应用信息**
   
   创建完成后，可获取以下信息：
   - APPID
   - 支付宝公钥
   - 支付宝网关地址（沙箱环境为 `https://openapi.alipaydev.com/gateway.do`）

### 4.2 生成密钥对

1. **在Windows环境下使用OpenSSL生成密钥对**

   如果没有安装OpenSSL，可下载[OpenSSL for Windows](https://slproweb.com/products/Win32OpenSSL.html)。

   打开命令提示符，运行：
   ```bash
   # 生成私钥
   openssl genrsa -out app_private_key.pem 2048
   
   # 从私钥生成公钥
   openssl rsa -in app_private_key.pem -pubout -out app_public_key.pem
   ```

2. **转换为PKCS8格式（支付宝推荐）**
   
   ```bash
   openssl pkcs8 -topk8 -inform PEM -in app_private_key.pem -outform PEM -nocrypt -out app_private_key_pkcs8.pem
   ```

3. **上传应用公钥**
   
   在支付宝开放平台沙箱应用页面，上传刚生成的应用公钥（app_public_key.pem的内容）。
   
   上传后，支付宝将生成对应的支付宝公钥，需要复制保存。

### 4.3 配置项目中的支付宝参数

1. **创建密钥目录**
   
   在项目根目录创建`keys`目录并复制密钥文件：
   ```bash
   mkdir -p keys
   copy app_private_key_pkcs8.pem keys/
   ```

2. **更新配置文件**
   
   编辑`ecommerce_system\settings.py`文件，添加以下内容：
   ```
   # 支付宝配置
   ALIPAY_APPID=你的APPID
   ALIPAY_APP_PRIVATE_KEY_PATH=keys/app_private_key_pkcs8.pem
   ALIPAY_PUBLIC_KEY=支付宝公钥内容（从开放平台获取）
   ALIPAY_GATEWAY=https://openapi.alipaydev.com/gateway.do
   ALIPAY_NOTIFY_URL=https://你的域名/payments/alipay/notify/
   ALIPAY_RETURN_URL=https://你的域名/payments/alipay/return/
   ```

   > 注意：`ALIPAY_NOTIFY_URL`和`ALIPAY_RETURN_URL`需要使用ngrok提供的公网域名。

3. **测试支付功能**
   
   - 启动开发服务器并确保ngrok正在运行
   - 访问商城，添加商品到购物车并结算
   - 选择支付宝支付方式
   - 使用沙箱环境提供的买家账号完成支付测试

## 5. 项目结构

```
ecommerce_system/
├── ecommerce_system/     # 核心项目配置
│   ├── settings.py       # 项目设置
│   ├── urls.py           # URL配置
│   └── ...
├── products/             # 商品应用
├── users/                # 用户应用
├── payments/             # 支付应用
├── recommend/            # 推荐系统应用
├── dashboard/            # 管理仪表盘应用
├── templates/            # HTML模板
├── static/               # 静态文件(CSS, JS, 图片)
├── media/                # 用户上传的文件
├── keys/                 # 支付相关密钥
├── manage.py             # Django管理脚本
└── requirements.txt      # 项目依赖
```

## 6. 常见问题与解决方案

### 6.1 数据库连接问题

**问题**: 无法连接到MySQL数据库

**解决方案**:
- 确认MySQL服务已启动（可在服务管理中查看）
- 验证数据库用户和密码是否正确
- 检查数据库配置信息是否正确

### 6.2 依赖安装问题

**问题**: 安装依赖包失败

**解决方案**:
- 确保pip已更新：`python -m pip install --upgrade pip`
- 尝试单独安装失败的包
- 检查Python版本是否符合要求

### 6.3 支付宝回调问题

**问题**: 支付成功但未收到回调通知

**解决方案**:
- 确认ngrok正常运行且可以访问
- 检查ALLOWED_HOSTS和CSRF_TRUSTED_ORIGINS设置是否正确
- 验证回调URL是否正确配置
- 查看Django日志文件检查错误信息

### 6.4 内网穿透不稳定

**问题**: ngrok连接频繁断开

**解决方案**:
- 免费版ngrok有使用限制，考虑升级付费版
- 尝试其他内网穿透工具，如frp或natapp
- 在本地测试完基本功能后，部署到云服务器进行进一步开发 