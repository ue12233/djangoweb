@echo off
echo ======================================================
echo 电商系统MySQL数据库初始化脚本
echo ======================================================
echo.

REM 检查Python环境
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到Python，请确保已安装Python并添加到PATH环境变量
    goto :end
)

REM 检查虚拟环境
if exist .venv\Scripts\activate.bat (
    echo [信息] 激活虚拟环境...
    call .venv\Scripts\activate.bat
) else (
    echo [警告] 未找到虚拟环境，使用系统Python环境
)

REM 安装依赖
echo [信息] 安装/更新依赖...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [错误] 安装依赖失败
    goto :end
)

REM 创建MySQL数据库
echo.
echo [信息] 初始化MySQL数据库...
python init_mysql_db.py
if %errorlevel% neq 0 (
    echo [错误] 初始化MySQL数据库失败
    goto :end
)

REM 执行数据库迁移
echo.
echo [信息] 执行数据库迁移...
python manage.py makemigrations
python manage.py migrate
if %errorlevel% neq 0 (
    echo [错误] 数据库迁移失败
    goto :end
)

REM 创建超级用户
echo.
echo [信息] 是否创建超级用户? (Y/N)
set /p create_superuser=
if /i "%create_superuser%"=="Y" (
    python manage.py createsuperuser
)

REM 加载初始数据
echo.
echo [信息] 是否加载初始数据? (Y/N)
set /p load_data=
if /i "%load_data%"=="Y" (
    python init_data.py
)

echo.
echo [成功] MySQL数据库设置完成!
echo.
echo 您现在可以运行以下命令启动开发服务器:
echo python manage.py runserver

:end
pause 