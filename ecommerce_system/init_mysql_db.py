#!/usr/bin/env python
"""
初始化MySQL数据库脚本
创建数据库并设置字符集
"""
import os
import sys
import pymysql
import logging
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

# 数据库配置
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', '123456'),
    'charset': 'utf8mb4',
}

DB_NAME = os.getenv('DB_NAME', 'ecommerce_db')

def create_database():
    """创建数据库"""
    try:
        # 连接MySQL服务器
        logger.info(f"正在连接MySQL服务器: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 检查数据库是否存在
        cursor.execute(f"SHOW DATABASES LIKE '{DB_NAME}'")
        result = cursor.fetchone()
        
        if result:
            logger.info(f"数据库 {DB_NAME} 已存在")
            # 删除现有数据库（可选）
            if input(f"是否删除现有数据库 {DB_NAME}? (y/n): ").lower() == 'y':
                logger.warning(f"正在删除数据库 {DB_NAME}")
                cursor.execute(f"DROP DATABASE {DB_NAME}")
                logger.info(f"数据库 {DB_NAME} 已删除")
            else:
                logger.info("保留现有数据库")
                return
        
        # 创建数据库
        logger.info(f"正在创建数据库 {DB_NAME}")
        cursor.execute(f"CREATE DATABASE {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        logger.info(f"数据库 {DB_NAME} 创建成功")
        
        # 关闭连接
        cursor.close()
        conn.close()
        
    except pymysql.Error as e:
        logger.error(f"MySQL错误: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"发生错误: {e}")
        sys.exit(1)

def main():
    """主函数"""
    logger.info("开始初始化MySQL数据库")
    create_database()
    logger.info("数据库初始化完成")
    
    # 提示用户运行迁移命令
    logger.info("\n接下来请运行以下命令完成数据库迁移:")
    logger.info("python manage.py migrate")
    
    # 提示用户加载初始数据
    logger.info("\n如需加载初始数据，请运行:")
    logger.info("python init_data.py")

if __name__ == "__main__":
    main() 