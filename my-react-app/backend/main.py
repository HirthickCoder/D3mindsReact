from fastapi import FastAPI, HTTPException, Depends, status, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import SessionLocal, engine, test_connection, Base
from models import MenuItem, HomePageContent
from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional
from datetime import datetime
import os
import sys

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Initialize FastAPI app
app = FastAPI(
    title="D3 Restaurant API",
    version="1.0.0",
    description="Restaurant Menu Management System API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware configuration
ALLOWED_ORIGINS = [
    "http://localhost:5173",      # Vite dev server
    "http://localhost:3000",      # React dev server
    "http://localhost:3002",      # Alternative React port
    "https://d3projectrestaurantsofficial-hfcyed4vbjuefabhh.southeastasia-01.azurewebsites.net",
    "https://*.azurewebsites.net"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup event - Initialize database
@app.on_event("startup")
async def startup_event():
    """Initialize database tables and verify connection on startup"""
    print("\n" + "="*50)
    print("🚀 Starting D3 Restaurant API...")
    print("="*50)
    
    # Test database connection
    if test_connection():
        try:
            # Create all tables
            Base.metadata.create_all(bind=engine)
            print("✅ Database tables created/verified successfully!")
            
            # Log table names
            from sqlalchemy import inspect
            inspector = inspect(engine)
            tables = inspector.get_table_names()
            print(f"📊 Available tables: {', '.join(tables)}")
            
        except Exception as e:
            print(f"❌ Error creating tables: {e}")
    else:
        print("⚠️  Warning: Could not connect to database")
        print("   Check your DATABASE_URL environment variable")
    
    print("="*50 + "\n")

# Database dependency
def get_db():
    """Database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class MenuItemBase(BaseModel):
    """Base schema for menu items"""
    name: str = Field(..., min_length=1, max_length=255, description="Item name")
    description: str = Field(..., min_length=1, max_length=1000, description="Item description")
    price: float = Field(..., gt=0, description="Item price (must be positive)")
    category: str = Field(..., min_length=1, max_length=100, description="Item category")
    image: Optional[str] = Field(None, max_length=500, description="Image URL")
    popular: bool = Field(default=False, description="Is this a popular item?")

class MenuItemCreate(MenuItemBase):
    """Schema for creating a menu item"""
    pass

class MenuItemUpdate(BaseModel):
    """Schema for updating a menu item (all fields optional)"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, min_length=1, max_length=1000)
    price: Optional[float] = Field(None, gt=0)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    image: Optional[str] = Field(None, max_length=500)
    popular: Optional[bool] = None

class MenuItemResponse(MenuItemBase):
    """Schema for menu item response"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

class HomePageContentBase(BaseModel):
    """Base schema for home page content"""
    section: str = Field(..., min_length=1, max_length=50)
    title: Optional[str] = Field(None, max_length=200)
    subtitle: Optional[str] = None
    content: Optional[str] = None
    image: Optional[str] = Field(None, max_length=500)
    button_text: Optional[str] = Field(None, max_length=50)
    button_link: Optional[str] = Field(None, max_length=100)
    active: bool = True
    order: int = 0

class HomePageContentResponse(HomePageContentBase):
    """Schema for home page content response"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

# ============================================================================
# ROOT & HEALTH CHECK ENDPOINTS
# ============================================================================

@app.get("/", tags=["Root"])
def read_root():
    """Root endpoint - API information"""
    return {
        "message": "Welcome to D3 Restaurant API",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "menu": "/api/menu/",
            "homepage": "/api/homepage/"
        }
    }

@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint
    - Tests database connectivity
    - Returns API status
    """
    db_status = "disconnected"
    db_type = "unknown"
    
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        db_status = "connected"
        db_type = engine.dialect.name
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return {
        "status": "healthy" if db_status == "connected" else "unhealthy",
        "service": "D3 Restaurant API",
        "version": "1.0.0",
        "database": {
            "status": db_status,
            "type": db_type
        },
        "environment": "production" if os.getenv("DATABASE_URL") else "development"
    }

# ============================================================================
# MENU ITEM ENDPOINTS
# ============================================================================

@app.get("/api/menu/", response_model=List[MenuItemResponse], tags=["Menu"])
def get_menu_items(
    response: Response,
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    popular: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    Get all menu items with optional filtering
    
    - **skip**: Number of items to skip (pagination)
    - **limit**: Maximum number of items to return
    - **category**: Filter by category
    - **popular**: Filter by popularity
    """
    # Set cache headers
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    try:
        query = db.query(MenuItem)
        
        # Apply filters
        if category:
            query = query.filter(MenuItem.category == category)
        if popular is not None:
            query = query.filter(MenuItem.popular == popular)
        
        # Execute query
        items = query.offset(skip).limit(limit).all()
        return items
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching menu items: {str(e)}"
        )

@app.get("/api/menu/{item_id}", response_model=MenuItemResponse, tags=["Menu"])
def get_menu_item(
    item_id: int,
    response: Response,
    db: Session = Depends(get_db)
):
    """Get a specific menu item by ID"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    
    try:
        db_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
        if db_item is None:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item with id {item_id} not found"
            )
        return db_item
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching menu item: {str(e)}"
        )

@app.post("/api/menu/", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED, tags=["Menu"])
def create_menu_item(
    item: MenuItemCreate,
    db: Session = Depends(get_db)
):
    """Create a new menu item"""
    try:
        db_item = MenuItem(**item.dict())
        db.add(db_item)
        db.commit()
        db.refresh(db_item)
        return db_item
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating menu item: {str(e)}"
        )

@app.put("/api/menu/{item_id}", response_model=MenuItemResponse, tags=["Menu"])
def update_menu_item(
    item_id: int,
    item: MenuItemUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing menu item"""
    try:
        db_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
        
        if db_item is None:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item with id {item_id} not found"
            )
        
        # Update only provided fields
        update_data = item.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_item, key, value)
        
        db.commit()
        db.refresh(db_item)
        return db_item
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error updating menu item: {str(e)}"
        )

@app.delete("/api/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Menu"])
def delete_menu_item(
    item_id: int,
    db: Session = Depends(get_db)
):
    """Delete a menu item"""
    try:
        db_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
        
        if db_item is None:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item with id {item_id} not found"
            )
        
        db.delete(db_item)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting menu item: {str(e)}"
        )

# ============================================================================
# HOME PAGE CONTENT ENDPOINTS (BONUS)
# ============================================================================

@app.get("/api/homepage/", response_model=List[HomePageContentResponse], tags=["Homepage"])
def get_homepage_content(
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    """Get all homepage content sections"""
    try:
        query = db.query(HomePageContent)
        if active_only:
            query = query.filter(HomePageContent.active == True)
        content = query.order_by(HomePageContent.order).all()
        return content
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching homepage content: {str(e)}"
        )

# ============================================================================
# RUN SERVER (for local development)
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"\n🚀 Starting server on port {port}...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True  # Auto-reload on code changes (development only)
    )