from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from database import Base

class PanRecord(Base):
    __tablename__ = "pan_records"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    date_of_birth = Column(String, nullable=False)   # stored as DD/MM/YYYY string
    pan_number = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
