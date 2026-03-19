from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()

class Contact(Base):
    """通讯录联系人模型"""
    __tablename__ = 'contacts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    position = Column(String(100))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'position': self.position,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else ''
        }

class DailyReport(Base):
    """工作日报模型"""
    __tablename__ = 'daily_reports'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    report_date = Column(String(50), nullable=False)
    reporter_name = Column(String(100))
    reporter_position = Column(String(100))
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_backed_up = Column(Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_date': self.report_date,
            'reporter_name': self.reporter_name,
            'reporter_position': self.reporter_position,
            'content': self.content,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else '',
            'is_backed_up': self.is_backed_up
        }

class Database:
    """数据库管理类"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        
        # 获取用户数据目录
        app_data = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
        os.makedirs(app_data, exist_ok=True)
        
        db_path = os.path.join(app_data, 'data.db')
        self.engine = create_engine(f'sqlite:///{db_path}', echo=False)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
    
    def get_session(self):
        return self.Session()
    
    def add_contact(self, name: str, position: str = '') -> Contact:
        """添加联系人"""
        session = self.get_session()
        try:
            contact = Contact(name=name, position=position)
            session.add(contact)
            session.commit()
            session.refresh(contact)
            return contact
        finally:
            session.close()
    
    def update_contact(self, contact_id: int, name: str, position: str) -> bool:
        """更新联系人"""
        session = self.get_session()
        try:
            contact = session.query(Contact).filter(Contact.id == contact_id).first()
            if contact:
                contact.name = name
                contact.position = position
                session.commit()
                return True
            return False
        finally:
            session.close()
    
    def delete_contact(self, contact_id: int) -> bool:
        """删除联系人"""
        session = self.get_session()
        try:
            contact = session.query(Contact).filter(Contact.id == contact_id).first()
            if contact:
                session.delete(contact)
                session.commit()
                return True
            return False
        finally:
            session.close()
    
    def get_contacts(self, search: str = '', limit: int = 100) -> list:
        """获取联系人列表"""
        session = self.get_session()
        try:
            query = session.query(Contact)
            if search:
                query = query.filter(
                    (Contact.name.like(f'%{search}%')) | 
                    (Contact.position.like(f'%{search}%'))
                )
            return [c.to_dict() for c in query.order_by(Contact.name).limit(limit).all()]
        finally:
            session.close()
    
    def add_report(self, report_date: str, reporter_name: str = '', 
                   reporter_position: str = '', content: str = '') -> DailyReport:
        """添加日报"""
        session = self.get_session()
        try:
            report = DailyReport(
                report_date=report_date,
                reporter_name=reporter_name,
                reporter_position=reporter_position,
                content=content
            )
            session.add(report)
            session.commit()
            session.refresh(report)
            return report
        finally:
            session.close()
    
    def update_report(self, report_id: int, report_date: str = None,
                      reporter_name: str = None, reporter_position: str = None,
                      content: str = None) -> bool:
        """更新日报"""
        session = self.get_session()
        try:
            report = session.query(DailyReport).filter(DailyReport.id == report_id).first()
            if report:
                if report_date is not None:
                    report.report_date = report_date
                if reporter_name is not None:
                    report.reporter_name = reporter_name
                if reporter_position is not None:
                    report.reporter_position = reporter_position
                if content is not None:
                    report.content = content
                session.commit()
                return True
            return False
        finally:
            session.close()
    
    def delete_report(self, report_id: int) -> bool:
        """删除日报"""
        session = self.get_session()
        try:
            report = session.query(DailyReport).filter(DailyReport.id == report_id).first()
            if report:
                session.delete(report)
                session.commit()
                return True
            return False
        finally:
            session.close()
    
    def get_reports(self, search: str = '', limit: int = 100) -> list:
        """获取日报列表"""
        session = self.get_session()
        try:
            query = session.query(DailyReport)
            if search:
                query = query.filter(
                    (DailyReport.report_date.like(f'%{search}%')) |
                    (DailyReport.reporter_name.like(f'%{search}%')) |
                    (DailyReport.content.like(f'%{search}%'))
                )
            return [r.to_dict() for r in query.order_by(DailyReport.report_date.desc()).limit(limit).all()]
        finally:
            session.close()
    
    def get_report_by_date(self, report_date: str) -> dict:
        """根据日期获取日报"""
        session = self.get_session()
        try:
            report = session.query(DailyReport).filter(
                DailyReport.report_date == report_date
            ).first()
            return report.to_dict() if report else None
        finally:
            session.close()
