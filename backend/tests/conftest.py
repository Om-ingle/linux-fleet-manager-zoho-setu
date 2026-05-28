"""Pytest configuration and fixtures."""
import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Node
from app.migrate import migrate_schema


@pytest.fixture(scope="function")
def engine():
    """Create a fresh test database engine for each test."""
    # Use in-memory SQLite with unique URI for each test
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    migrate_schema(engine)  # Run migrations to create templates, etc.
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db(engine):
    """Get a fresh test database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(autocommit=False, autoflush=False, bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def test_node(db):
    """Create a test node."""
    node = Node(
        hostname="test-node-1",
        ip_address="192.168.1.10",
        ssh_user="ops",
        ssh_port=22,
        role="worker",
        region="IN-WE",
        status="active",
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


@pytest.fixture
def test_nodes(db):
    """Create multiple test nodes."""
    nodes = []
    for i in range(5):
        node = Node(
            hostname=f"test-node-{i+1}",
            ip_address=f"192.168.1.{10+i}",
            ssh_user="ops",
            ssh_port=22,
            role="worker",
            region="IN-WE",
            status="active",
        )
        db.add(node)
        nodes.append(node)
    db.commit()
    for node in nodes:
        db.refresh(node)
    return nodes
