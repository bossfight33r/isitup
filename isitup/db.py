from contextlib import contextmanager

from sqlalchemy import UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

DB_URL = "sqlite:///data.db"

class Base(DeclarativeBase):
    pass

class Host(Base):
    __tablename__ = "hosts"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    host: Mapped[str]
    port: Mapped[int] = mapped_column(default=22)
    user: Mapped[str]
    key_path: Mapped[str | None] = mapped_column(default=None)

class AlertState(Base):
    __tablename__ = "alert_state"
    id: Mapped[int] = mapped_column(primary_key=True)
    host: Mapped[str]
    metric: Mapped[str]
    fired_at: Mapped[float]
    __table_args__ = (UniqueConstraint("host", "metric"),)

engine = create_engine(DB_URL)

@contextmanager
def session():
    with Session(engine) as s:
        yield s
        s.commit()

def init():
    Base.metadata.create_all(engine)

def _row(h):
    return (h.name, h.host, h.port, h.user, h.key_path)

def add(name, host, user, port=22, key_path=None):
    with session() as s:
        s.add(Host(name=name, host=host, user=user, port=port, key_path=key_path))

def list_hosts():
    with session() as s:
        return [_row(h) for h in s.query(Host).order_by(Host.name).all()]

def get(name):
    with session() as s:
        h = s.query(Host).filter_by(name=name).first()
        return _row(h) if h else None

def remove(name):
    with session() as s:
        s.query(Host).filter_by(name=name).delete()

def update(name, **fields):
    with session() as s:
        s.query(Host).filter_by(name=name).update(fields)

def alert_active(host, metric):
    with session() as s:
        return s.query(AlertState).filter_by(host=host, metric=metric).first() is not None

def alert_fire(host, metric, ts):
    with session() as s:
        if s.query(AlertState).filter_by(host=host, metric=metric).first():
            return False
        s.add(AlertState(host=host, metric=metric, fired_at=ts))
        return True

def alert_clear(host, metric):
    with session() as s:
        s.query(AlertState).filter_by(host=host, metric=metric).delete()
