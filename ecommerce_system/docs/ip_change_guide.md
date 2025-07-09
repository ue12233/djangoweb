# IP或域名变更指南

当您的ngrok域名或IP地址发生变化时，需要更新系统中的几处配置，以确保应用能够正常运行。本文档将指导您完成必要的更改。

## 1. 更新Django设置文件

最重要的是更新Django的`settings.py`文件中的主机和CSRF设置：

**文件路径**：`ecommerce_system/ecommerce_system/settings.py`

需要修改的内容：

```python
# 允许的主机
ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
    '0619-115-46-201-209.ngrok-free.app',  # 更新为最新的ngrok域名
    '.ngrok-free.app',  # 允许所有 ngrok-free.app 子域名
]

# CSRF 设置
CSRF_TRUSTED_ORIGINS = [
    'https://0619-115-46-201-209.ngrok-free.app',  # 更新为最新的ngrok域名
    'https://*.ngrok-free.app',  # 允许所有 ngrok-free.app HTTPS 子域名
]
```

将上述配置中的`0619-115-46-201-209.ngrok-free.app`更改为您的新ngrok域名。

## 2. 重启Django服务器

更新配置后，需要重启Django服务器以应用新的设置：

```bash
# 停止当前运行的服务器（通常按Ctrl+C）
# 然后重新启动
python manage.py runserver
```

## 3. 如果使用了硬编码的URL

检查项目中是否有硬编码的URL引用，尤其是在以下文件中：

- JavaScript文件
- 模板文件中的绝对URL
- 视图函数中的重定向URL

## 4. 更新ngrok配置（如需要）

如果您使用自定义ngrok配置文件，也需要更新：

```yaml
# ngrok.yml
authtoken: your_auth_token
tunnels:
  django:
    proto: http
    addr: 8000
    subdomain: your-new-subdomain  # 更新为新的子域名
```

## 5. 检查中间件设置

确保ngrok相关的中间件正常工作，特别是用于处理ngrok请求头的中间件：

**文件路径**：`ecommerce_system/ecommerce_system/middleware.py`

中间件应该正确配置，以便为所有请求添加适当的头信息。

## 6. 测试确认

更新配置后，请执行以下测试以确保一切正常：

1. 通过ngrok URL访问网站首页
2. 测试表单提交功能（确认CSRF保护正常工作）
3. 测试用户登录/注册功能
4. 测试任何涉及文件上传的功能

## 疑难解答

如果遇到问题，请检查：

- Django错误日志（`debug.log`）
- 浏览器控制台中的错误信息
- 确保新的ngrok会话是活跃的

最常见的错误是CSRF验证失败或主机不被允许。这通常表示您需要更新`ALLOWED_HOSTS`和`CSRF_TRUSTED_ORIGINS`设置。

## 注意事项

- 免费版ngrok每次重启都会分配新的随机域名
- 如果您频繁更改IP/域名，可以考虑升级到付费版ngrok以获得静态域名
- 为了简化这个过程，您可以考虑使用环境变量或配置文件来存储域名，而不是直接硬编码在settings.py中 