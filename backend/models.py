from sqlalchemy import Column, Integer, Float, Date, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class SatelliteData(Base):
    __tablename__ = 'satellite_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    lat = Column(Float, nullable=False, index=True)
    lon = Column(Float, nullable=False, index=True)
    hcho = Column(Float)
    no2 = Column(Float)
    so2 = Column(Float)
    co = Column(Float)
    temp = Column(Float)
    humidity = Column(Float)
    wind = Column(Float)

class Hotspot(Base):
    __tablename__ = 'hotspots'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    lat = Column(Float, nullable=False, index=True)
    lon = Column(Float, nullable=False, index=True)
    severity = Column(Float)
    source = Column(String(100))

class Prediction(Base):
    __tablename__ = 'predictions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    lat = Column(Float, nullable=False, index=True)
    lon = Column(Float, nullable=False, index=True)
    predicted_aqi = Column(Float)
    confidence = Column(Float)

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True, index=True)
    role = Column(String(50), nullable=False)
