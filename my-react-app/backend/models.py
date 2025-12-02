from sqlalchemy import Column, Integer, String, Float, Text, Boolean, DateTime
from sqlalchemy.sql import func
from database import Base

class MenuItem(Base):
    """Menu Item Model - represents restaurant menu items"""
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(String(1000), nullable=False)
    price = Column(Float, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    image = Column(String(500), nullable=True)
    popular = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<MenuItem(id={self.id}, name='{self.name}', category='{self.category}')>"


class HomePageContent(Base):
    """Home Page Content Model - for managing homepage sections"""
    __tablename__ = "home_page_content"
    
    id = Column(Integer, primary_key=True, index=True)
    section = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(200))
    subtitle = Column(Text)
    content = Column(Text)
    image = Column(String(500))
    button_text = Column(String(50))
    button_link = Column(String(100))
    active = Column(Boolean, default=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<HomePageContent(id={self.id}, section='{self.section}')>"