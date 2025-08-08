"""
数据库配置和连接管理
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from config.settings import settings


# 创建数据库引擎
if settings.database_url.startswith("sqlite"):
    # SQLite特殊配置
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=settings.debug
    )
else:
    # 其他数据库配置
    engine = create_engine(
        settings.database_url,
        echo=settings.debug
    )

# 创建SessionLocal类
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# 数据库依赖
def get_db() -> Session:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 初始化数据库
def init_db():
    """初始化数据库表"""
    from app.models import Base
    Base.metadata.create_all(bind=engine)


# 创建超级用户
async def create_superuser():
    """创建超级用户"""
    from app.models.user import User
    from app.core.security import get_password_hash
    
    db = SessionLocal()
    try:
        # 检查是否已存在超级用户
        existing_user = db.query(User).filter(User.is_superuser == True).first()
        if existing_user:
            return existing_user
            
        # 创建超级用户
        superuser = User(
            username="admin",
            email="admin@example.com",
            hashed_password=get_password_hash("admin123"),
            full_name="System Administrator",
            is_active=True,
            is_superuser=True
        )
        db.add(superuser)
        db.commit()
        db.refresh(superuser)
        return superuser
    finally:
        db.close()