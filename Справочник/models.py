from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Numeric, BigInteger, FetchedValue
from database import Base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

class Tests(Base):
    __tablename__ = "tests"
    id = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    components = relationship("Components", back_populates="test")

class Components(Base):
    __tablename__ = "components"
    id = Column(Integer, primary_key=True)
    test_id = Column(Integer, ForeignKey("tests.id"))
    name = Column(Text, nullable=False)
    unit = Column(Text, nullable=False)

    test = relationship("Tests", back_populates="components")
    results = relationship("Results", back_populates="component")

class Results(Base):
    __tablename__ = "results"
    id = Column(BigInteger, primary_key=True)
    component_id = Column(Integer, ForeignKey("components.id"))
    instrument = Column(Text)
    value = Column(Numeric(12,4))
    status = Column(String, server_default=FetchedValue())

    component = relationship("Components", back_populates="results")
