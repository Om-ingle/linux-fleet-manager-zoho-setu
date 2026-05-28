"""Unit tests for carbon accounting functions."""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, Node, CarbonData, NodePowerProfile, GridIntensityCache
from app.services.carbon import (
    estimate_power_accurate,
    get_or_create_node_power_profile,
    get_grid_intensity_cached,
    calculate_carbon_trend,
    generate_recommendations,
    calculate_kg_co2,
)


@pytest.fixture
def db():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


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


class TestNodePowerProfile:
    """Test node power profile creation and retrieval."""
    
    def test_create_power_profile(self, db, test_node):
        """Should create a power profile for a node."""
        profile = get_or_create_node_power_profile(db, test_node)
        assert profile.node_id == test_node.id
        assert profile.cpu_cores == 4
        assert profile.cpu_tdp == 95.0
        assert profile.base_power_watts == 15.0
    
    def test_get_existing_profile(self, db, test_node):
        """Should retrieve existing profile without creating duplicate."""
        profile1 = get_or_create_node_power_profile(db, test_node)
        profile2 = get_or_create_node_power_profile(db, test_node)
        assert profile1.id == profile2.id
        
        # Verify only one profile exists
        profiles = db.query(NodePowerProfile).filter(
            NodePowerProfile.node_id == test_node.id
        ).all()
        assert len(profiles) == 1


class TestAccuratePowerEstimation:
    """Test accurate power estimation."""
    
    def test_idle_power(self, db, test_node):
        """Idle system should use base power."""
        power = estimate_power_accurate(db, test_node, cpu=0.0, memory=0.0, disk=0.0)
        assert power == 15.0  # Base power only
    
    def test_full_load_power(self, db, test_node):
        """Full load should include all components."""
        power = estimate_power_accurate(db, test_node, cpu=100.0, memory=100.0, disk=100.0)
        # Base (15) + CPU (95) + Memory (10) + Disk (5) = 125
        assert power == 125.0
    
    def test_partial_load_power(self, db, test_node):
        """Partial load should scale proportionally."""
        power = estimate_power_accurate(db, test_node, cpu=50.0, memory=50.0, disk=50.0)
        # Base (15) + CPU (47.5) + Memory (5) + Disk (2.5) = 70
        assert power == 70.0
    
    def test_power_clamped_to_range(self, db, test_node):
        """Power should be clamped to 0-500W range."""
        # Test negative (should clamp to 0)
        power = estimate_power_accurate(db, test_node, cpu=-50.0, memory=-50.0)
        assert power >= 0.0
        
        # Test very high (should clamp to 500)
        power = estimate_power_accurate(db, test_node, cpu=200.0, memory=200.0, disk=200.0)
        assert power <= 500.0


class TestGridIntensityCache:
    """Test grid intensity caching."""
    
    def test_cache_miss_stores_value(self, db):
        """Cache miss should store value with expiration."""
        intensity = get_grid_intensity_cached(db, region="IN-WE")
        assert intensity > 0
        
        # Verify cache entry exists
        cache_entry = db.query(GridIntensityCache).filter(
            GridIntensityCache.region == "IN-WE"
        ).first()
        assert cache_entry is not None
        assert cache_entry.intensity == intensity
    
    def test_cache_hit_returns_cached_value(self, db):
        """Cache hit should return cached value without API call."""
        # First call
        intensity1 = get_grid_intensity_cached(db, region="IN-WE")
        
        # Second call should return same value
        intensity2 = get_grid_intensity_cached(db, region="IN-WE")
        assert intensity1 == intensity2
    
    def test_cache_expiration(self, db):
        """Expired cache should be refreshed."""
        # Create expired cache entry
        now = datetime.utcnow()
        cache_entry = GridIntensityCache(
            region="IN-WE",
            intensity=100,
            cached_at=now - timedelta(hours=2),
            expires_at=now - timedelta(hours=1),
        )
        db.add(cache_entry)
        db.commit()
        
        # Get intensity should refresh cache
        intensity = get_grid_intensity_cached(db, region="IN-WE")
        assert intensity > 0
        
        # Verify cache was updated
        updated_entry = db.query(GridIntensityCache).filter(
            GridIntensityCache.region == "IN-WE"
        ).first()
        assert updated_entry.expires_at > now


class TestCarbonCalculation:
    """Test CO₂ calculation."""
    
    def test_calculate_kg_co2(self):
        """Should calculate CO₂ correctly."""
        # 100W * 342 g/kWh * 1 hour = 0.0342 kg
        kg = calculate_kg_co2(power_watts=100.0, grid_intensity=342, hours=1.0)
        assert abs(kg - 0.0342) < 0.0001
    
    def test_calculate_kg_co2_multiple_hours(self):
        """Should scale with hours."""
        kg_1h = calculate_kg_co2(power_watts=100.0, grid_intensity=342, hours=1.0)
        kg_24h = calculate_kg_co2(power_watts=100.0, grid_intensity=342, hours=24.0)
        assert abs(kg_24h - kg_1h * 24) < 0.0001


class TestCarbonTrendAnalysis:
    """Test carbon trend analysis."""
    
    def test_trend_with_no_data(self, db):
        """Should handle empty database."""
        trend = calculate_carbon_trend(db, days=7)
        assert trend["total_kg"] == 0.0
        assert trend["trend"] == "insufficient_data"
        assert len(trend["per_node"]) == 0
    
    def test_trend_with_single_node(self, db, test_node):
        """Should calculate trend for single node."""
        # Add some carbon data
        now = datetime.utcnow()
        for i in range(7):
            timestamp = now - timedelta(days=i)
            carbon = CarbonData(
                node_id=test_node.id,
                timestamp=timestamp,
                kg_co2=1.0,
                power_watts=100.0,
                grid_intensity=342,
                region="IN-WE",
            )
            db.add(carbon)
        db.commit()
        
        trend = calculate_carbon_trend(db, days=7)
        assert trend["total_kg"] == 7.0
        assert len(trend["per_node"]) == 1
        assert trend["per_node"][0]["hostname"] == "test-node-1"
    
    def test_trend_rising(self, db, test_node):
        """Should detect rising trend."""
        now = datetime.utcnow()
        # Create rising trend: 1, 2, 3, 4, 5, 6, 7
        for i in range(7):
            timestamp = now - timedelta(days=6-i)
            carbon = CarbonData(
                node_id=test_node.id,
                timestamp=timestamp,
                kg_co2=float(i + 1),
                power_watts=100.0,
                grid_intensity=342,
                region="IN-WE",
            )
            db.add(carbon)
        db.commit()
        
        trend = calculate_carbon_trend(db, days=7)
        assert trend["trend"] == "rising"
    
    def test_trend_falling(self, db, test_node):
        """Should detect falling trend."""
        now = datetime.utcnow()
        # Create falling trend: 7, 6, 5, 4, 3, 2, 1
        for i in range(7):
            timestamp = now - timedelta(days=6-i)
            carbon = CarbonData(
                node_id=test_node.id,
                timestamp=timestamp,
                kg_co2=float(7 - i),
                power_watts=100.0,
                grid_intensity=342,
                region="IN-WE",
            )
            db.add(carbon)
        db.commit()
        
        trend = calculate_carbon_trend(db, days=7)
        assert trend["trend"] == "falling"
    
    def test_trend_stable(self, db, test_node):
        """Should detect stable trend."""
        now = datetime.utcnow()
        # Create stable trend: 5, 5, 5, 5, 5, 5, 5
        for i in range(7):
            timestamp = now - timedelta(days=6-i)
            carbon = CarbonData(
                node_id=test_node.id,
                timestamp=timestamp,
                kg_co2=5.0,
                power_watts=100.0,
                grid_intensity=342,
                region="IN-WE",
            )
            db.add(carbon)
        db.commit()
        
        trend = calculate_carbon_trend(db, days=7)
        assert trend["trend"] == "stable"


class TestRecommendationGeneration:
    """Test recommendation generation."""
    
    def test_no_recommendations_with_no_data(self, db):
        """Should generate no recommendations with no data."""
        recommendations = generate_recommendations(db)
        assert len(recommendations) == 0
    
    def test_consolidation_recommendation(self, db):
        """Should recommend consolidation for underutilized nodes."""
        # Create multiple underutilized nodes
        now = datetime.utcnow()
        for node_num in range(3):
            node = Node(
                hostname=f"test-node-{node_num}",
                ip_address=f"192.168.1.{10+node_num}",
                ssh_user="ops",
                ssh_port=22,
                role="worker",
                region="IN-WE",
                status="active",
            )
            db.add(node)
            db.flush()
            
            # Add low carbon data
            for i in range(7):
                timestamp = now - timedelta(days=i)
                carbon = CarbonData(
                    node_id=node.id,
                    timestamp=timestamp,
                    kg_co2=0.1,  # Very low
                    power_watts=20.0,
                    grid_intensity=342,
                    region="IN-WE",
                )
                db.add(carbon)
        db.commit()
        
        recommendations = generate_recommendations(db)
        # Should have consolidation recommendation
        consolidation_recs = [r for r in recommendations if r.recommendation_type == "consolidation"]
        assert len(consolidation_recs) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
