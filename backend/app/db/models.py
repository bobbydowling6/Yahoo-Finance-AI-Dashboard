from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DATABASE_URL = "sqlite:///./finance_app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    portfolio_items = relationship("Portfolio", back_populates="owner", cascade="all, delete-orphan")

class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    ticker = Column(String, index=True, nullable=False)
    shares = Column(Float, nullable=False, default=1.0)
    buy_price = Column(Float, nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="portfolio_items")  

class RAGInteraction(Base):
    __tablename__ = "rag_interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    retrieved_sources = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User")
    feedback = relationship(
        "RAGFeedback",
        back_populates="interaction",
        cascade="all, delete-orphan",
        uselist=False,
    )


class RAGFeedback(Base):
    __tablename__ = "rag_feedback"

    id = Column(Integer, primary_key=True, index=True)
    interaction_id = Column(
        Integer,
        ForeignKey("rag_interactions.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    rating = Column(String, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    interaction = relationship("RAGInteraction", back_populates="feedback")      

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()    