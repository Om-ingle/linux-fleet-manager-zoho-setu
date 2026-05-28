"""Integration tests for Linux Fleet Manager API."""
import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    Node, Prediction, CarbonData, SelfHealRule, RuleExecutionHistory,
    RuleTemplate, DemandSuggestion, BackgroundJobRun
)
from app.services import (
    predictions as pred_service,
    carbon as carbon_service,
    self_healing as heal_service,
    demand_response as dr_service,
    background_jobs as job_service,
)
from app.schemas import (
    SelfHealRuleCreate, DemandSuggestionOut
)


# Note: db, engine, test_node, test_nodes fixtures are provided by conftest.py
# This ensures each test gets a fresh in-memory database


# ============================================================================
# PREDICTION TESTS
# ============================================================================

class TestPredictions:
    """Test prediction service."""

    def test_create_prediction(self, db: Session, test_node: Node):
        """Test creating a prediction."""
        prediction = Prediction(
            node_id=test_node.id,
            hostname=test_node.hostname,
            title="High CPU Usage",
            detail="CPU usage is consistently above 85%",
            severity="critical",
            confidence=0.85,
            eta_hours=24,
            metric="cpu",
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        assert prediction.id is not None
        assert prediction.node_id == test_node.id
        assert prediction.confidence == 0.85
        assert prediction.severity == "critical"

    def test_prediction_history(self, db: Session, test_node: Node):
        """Test prediction history tracking."""
        prediction = Prediction(
            node_id=test_node.id,
            hostname=test_node.hostname,
            title="High Memory",
            detail="Memory usage rising",
            severity="warning",
            confidence=0.65,
            eta_hours=48,
            metric="memory",
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        # Add history points
        from app.models import PredictionHistory
        for i in range(5):
            history = PredictionHistory(
                prediction_id=prediction.id,
                timestamp=datetime.utcnow() - timedelta(hours=5-i),
                score=0.5 + (i * 0.05),
            )
            db.add(history)
        db.commit()

        # Verify history
        assert len(prediction.history) == 5
        assert prediction.history[0].score == 0.5
        assert prediction.history[-1].score == 0.7

    def test_dismiss_prediction(self, db: Session, test_node: Node):
        """Test dismissing a prediction."""
        prediction = Prediction(
            node_id=test_node.id,
            hostname=test_node.hostname,
            title="Test Prediction",
            detail="Test",
            severity="info",
            confidence=0.5,
            eta_hours=24,
            metric="cpu",
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        # Dismiss
        prediction.dismissed_at = datetime.utcnow()
        db.commit()
        db.refresh(prediction)

        assert prediction.dismissed_at is not None


# ============================================================================
# CARBON TESTS
# ============================================================================

class TestCarbon:
    """Test carbon accounting service."""

    def test_record_carbon_data(self, db: Session, test_node: Node):
        """Test recording carbon data."""
        carbon = CarbonData(
            node_id=test_node.id,
            timestamp=datetime.utcnow(),
            kg_co2=0.5,
            power_watts=150,
            grid_intensity=342,
            region="IN-WE",
        )
        db.add(carbon)
        db.commit()
        db.refresh(carbon)

        assert carbon.id is not None
        assert carbon.kg_co2 == 0.5
        assert carbon.power_watts == 150

    def test_carbon_trend_analysis(self, db: Session, test_node: Node):
        """Test carbon trend analysis."""
        # Add carbon data for 7 days
        now = datetime.utcnow()
        for day in range(7):
            timestamp = now - timedelta(days=6-day)
            for hour in range(24):
                carbon = CarbonData(
                    node_id=test_node.id,
                    timestamp=timestamp.replace(hour=hour),
                    kg_co2=0.5 + (day * 0.1),  # Increasing trend
                    power_watts=150,
                    grid_intensity=342,
                    region="IN-WE",
                )
                db.add(carbon)
        db.commit()

        # Query last 7 days
        cutoff = now - timedelta(days=7)
        data = db.query(CarbonData).filter(
            CarbonData.node_id == test_node.id,
            CarbonData.timestamp >= cutoff,
        ).all()

        assert len(data) == 7 * 24
        # Verify trend is increasing
        daily_totals = {}
        for d in data:
            day = d.timestamp.date()
            if day not in daily_totals:
                daily_totals[day] = 0
            daily_totals[day] += d.kg_co2

        totals = list(daily_totals.values())
        assert totals[-1] > totals[0]  # Last day > first day

    def test_carbon_per_node(self, db: Session, test_nodes: list):
        """Test carbon calculation per node."""
        now = datetime.utcnow()
        for node in test_nodes:
            for i in range(24):
                carbon = CarbonData(
                    node_id=node.id,
                    timestamp=now - timedelta(hours=24-i),
                    kg_co2=0.5,
                    power_watts=150,
                    grid_intensity=342,
                    region="IN-WE",
                )
                db.add(carbon)
        db.commit()

        # Verify each node has data
        for node in test_nodes:
            data = db.query(CarbonData).filter(
                CarbonData.node_id == node.id
            ).all()
            assert len(data) == 24


# ============================================================================
# SELF-HEALING RULES TESTS
# ============================================================================

class TestSelfHealingRules:
    """Test self-healing rules service."""

    def test_validate_rule_valid(self):
        """Test validating a valid rule."""
        is_valid, error = heal_service.validate_rule(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            action="restart_service",
            target="nginx",
        )
        assert is_valid is True
        assert error is None

    def test_validate_rule_invalid_metric(self):
        """Test validating with invalid metric."""
        is_valid, error = heal_service.validate_rule(
            metric="invalid",
            comparator=">",
            threshold=75.0,
            action="restart_service",
            target="nginx",
        )
        assert is_valid is False
        assert "Invalid metric" in error

    def test_validate_rule_invalid_threshold(self):
        """Test validating with invalid threshold."""
        is_valid, error = heal_service.validate_rule(
            metric="cpu",
            comparator=">",
            threshold=150.0,  # > 100
            action="restart_service",
            target="nginx",
        )
        assert is_valid is False
        assert "Invalid threshold" in error

    def test_create_rule(self, db: Session):
        """Test creating a rule."""
        rule_data = SelfHealRuleCreate(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="restart_service",
            target="nginx",
            enabled=True,
        )
        rule = heal_service.create_rule(db, rule_data)

        assert rule.id is not None
        assert rule.metric == "cpu"
        assert rule.threshold == 75.0

    def test_rule_execution_history(self, db: Session, test_node: Node):
        """Test tracking rule execution."""
        rule = SelfHealRule(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="restart_service",
            target="nginx",
            enabled=True,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)

        # Track execution
        history = heal_service.track_rule_execution(
            db,
            rule_id=rule.id,
            node_id=test_node.id,
            metric_value=85.5,
            action_taken="restart_service",
            success=True,
            before_value=85.5,
            after_value=45.2,
        )

        assert history.id is not None
        assert history.success is True
        assert history.improvement_percent == pytest.approx(47.2, rel=0.1)

    def test_remediation_success_tracking(self, db: Session, test_node: Node):
        """Test tracking remediation success."""
        rule = SelfHealRule(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="restart_service",
            target="nginx",
            enabled=True,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)

        # Add successful executions
        for i in range(8):
            heal_service.track_rule_execution(
                db,
                rule_id=rule.id,
                node_id=test_node.id,
                metric_value=80.0 + i,
                action_taken="restart_service",
                success=True,
                before_value=80.0 + i,
                after_value=40.0 + i,
            )

        # Add failed executions
        for i in range(2):
            heal_service.track_rule_execution(
                db,
                rule_id=rule.id,
                node_id=test_node.id,
                metric_value=85.0,
                action_taken="restart_service",
                success=False,
                error_message="Service not responding",
            )

        # Get stats
        stats = heal_service.track_remediation_success(db, rule.id)

        assert stats["total_executions"] == 10
        assert stats["successful"] == 8
        assert stats["failed"] == 2
        assert stats["success_rate"] == 80.0

    def test_rule_templates(self, db: Session):
        """Test rule templates."""
        templates = heal_service.get_rule_templates(db)

        assert len(templates) >= 10
        assert any(t["name"] == "High CPU Usage" for t in templates)
        assert any(t["metric"] == "cpu" for t in templates)

    def test_create_rule_from_template(self, db: Session):
        """Test creating rule from template."""
        templates = heal_service.get_rule_templates(db)
        template_id = templates[0]["id"]

        rule = heal_service.create_rule_from_template(
            db,
            template_id=template_id,
            overrides={"threshold": 80.0},
        )

        assert rule is not None
        assert rule.threshold == 80.0

    def test_conflict_detection(self, db: Session):
        """Test detecting conflicting rules."""
        # Create scale_up rule
        rule1 = SelfHealRule(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="scale_up",
            target="cpu",
            enabled=True,
        )
        db.add(rule1)

        # Create scale_down rule on same metric
        rule2 = SelfHealRule(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="scale_down",
            target="cpu",
            enabled=True,
        )
        db.add(rule2)
        db.commit()

        # Detect conflicts
        conflicts = heal_service.detect_rule_conflicts(db)

        assert len(conflicts) > 0
        assert any(c["type"] == "conflicting_actions" for c in conflicts)


# ============================================================================
# DEMAND RESPONSE TESTS
# ============================================================================

class TestDemandResponse:
    """Test demand response service."""

    def test_generate_suggestions(self, db: Session, test_nodes: list):
        """Test generating suggestions."""
        # Add carbon data
        now = datetime.utcnow()
        for node in test_nodes:
            for hour in range(24):
                carbon = CarbonData(
                    node_id=node.id,
                    timestamp=now - timedelta(hours=24-hour),
                    kg_co2=0.5,
                    power_watts=150,
                    grid_intensity=342 if hour < 12 else 450,  # Peak at noon
                    region="IN-WE",
                )
                db.add(carbon)
        db.commit()

        # Generate suggestions
        suggestions = dr_service.generate_suggestions(db)

        assert len(suggestions) > 0
        assert any(s.title == "Consolidate Workloads" for s in suggestions)

    def test_accept_suggestion(self, db: Session):
        """Test accepting a suggestion."""
        suggestion = DemandSuggestion(
            title="Test Suggestion",
            detail="Test detail",
            savings_kg=1.5,
            status="pending",
        )
        db.add(suggestion)
        db.commit()
        db.refresh(suggestion)

        # Accept
        result = dr_service.accept_suggestion(db, suggestion.id)

        assert result.status == "accepted"

    def test_schedule_suggestion(self, db: Session):
        """Test scheduling a suggestion."""
        suggestion = DemandSuggestion(
            title="Test Suggestion",
            detail="Test detail",
            savings_kg=1.5,
            status="pending",
        )
        db.add(suggestion)
        db.commit()
        db.refresh(suggestion)

        # Schedule
        scheduled_time = (datetime.utcnow() + timedelta(days=1)).isoformat()
        result = dr_service.schedule_suggestion(db, suggestion.id, scheduled_time)

        assert result.status == "scheduled"
        assert result.scheduled_time is not None

    def test_dismiss_suggestion(self, db: Session):
        """Test dismissing a suggestion."""
        suggestion = DemandSuggestion(
            title="Test Suggestion",
            detail="Test detail",
            savings_kg=1.5,
            status="pending",
        )
        db.add(suggestion)
        db.commit()
        db.refresh(suggestion)

        # Dismiss
        result = dr_service.dismiss_suggestion(db, suggestion.id)

        assert result.status == "dismissed"

    def test_demand_response_stats(self, db: Session):
        """Test getting demand response statistics."""
        # Add suggestions with different statuses
        for status in ["pending", "accepted", "dismissed", "scheduled"]:
            suggestion = DemandSuggestion(
                title=f"Suggestion {status}",
                detail="Test",
                savings_kg=1.0,
                status=status,
            )
            db.add(suggestion)
        db.commit()

        # Get stats
        stats = dr_service.get_demand_response_stats(db)

        assert stats["total_suggestions"] >= 4
        assert stats["pending"] >= 1
        assert stats["accepted"] >= 1
        assert stats["dismissed"] >= 1
        assert stats["scheduled"] >= 1


# ============================================================================
# BACKGROUND JOBS TESTS
# ============================================================================

class TestBackgroundJobs:
    """Test background job service."""

    def test_job_run_creation(self, db: Session):
        """Test creating a job run record."""
        job_run = BackgroundJobRun(
            job_name="predictions",
            status="completed",
            triggered_by="scheduler",
            started_at=datetime.utcnow(),
            finished_at=datetime.utcnow() + timedelta(seconds=5),
            duration_seconds=5.0,
            result={"predictions_created": 3},
        )
        db.add(job_run)
        db.commit()
        db.refresh(job_run)

        assert job_run.id is not None
        assert job_run.status == "completed"
        assert job_run.duration_seconds == 5.0

    def test_job_run_with_error(self, db: Session):
        """Test recording a failed job run."""
        job_run = BackgroundJobRun(
            job_name="carbon",
            status="failed",
            triggered_by="manual",
            started_at=datetime.utcnow(),
            finished_at=datetime.utcnow() + timedelta(seconds=2),
            duration_seconds=2.0,
            error="API connection timeout",
        )
        db.add(job_run)
        db.commit()
        db.refresh(job_run)

        assert job_run.status == "failed"
        assert job_run.error is not None

    def test_job_history_query(self, db: Session):
        """Test querying job history."""
        # Add multiple job runs
        for i in range(5):
            job_run = BackgroundJobRun(
                job_name="predictions",
                status="completed" if i % 2 == 0 else "failed",
                triggered_by="scheduler",
                started_at=datetime.utcnow() - timedelta(hours=5-i),
                finished_at=datetime.utcnow() - timedelta(hours=5-i) + timedelta(seconds=5),
                duration_seconds=5.0,
            )
            db.add(job_run)
        db.commit()

        # Query
        runs = db.query(BackgroundJobRun).filter(
            BackgroundJobRun.job_name == "predictions"
        ).all()

        assert len(runs) >= 5
        assert any(r.status == "completed" for r in runs)
        assert any(r.status == "failed" for r in runs)


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestIntegration:
    """End-to-end integration tests."""

    def test_full_prediction_workflow(self, db: Session, test_node: Node):
        """Test complete prediction workflow."""
        # 1. Create prediction
        prediction = Prediction(
            node_id=test_node.id,
            hostname=test_node.hostname,
            title="High CPU",
            detail="CPU rising",
            severity="critical",
            confidence=0.85,
            eta_hours=24,
            metric="cpu",
        )
        db.add(prediction)
        db.commit()
        db.refresh(prediction)

        # 2. Add history
        from app.models import PredictionHistory
        for i in range(5):
            history = PredictionHistory(
                prediction_id=prediction.id,
                timestamp=datetime.utcnow() - timedelta(hours=5-i),
                score=0.5 + (i * 0.1),
            )
            db.add(history)
        db.commit()

        # 3. Verify
        assert prediction.id is not None
        assert len(prediction.history) == 5
        assert prediction.history[-1].score == 0.9

    def test_full_carbon_workflow(self, db: Session, test_node: Node):
        """Test complete carbon accounting workflow."""
        # 1. Record carbon data
        now = datetime.utcnow()
        for i in range(24):
            carbon = CarbonData(
                node_id=test_node.id,
                timestamp=now - timedelta(hours=24-i),
                kg_co2=0.5,
                power_watts=150,
                grid_intensity=342,
                region="IN-WE",
            )
            db.add(carbon)
        db.commit()

        # 2. Query
        data = db.query(CarbonData).filter(
            CarbonData.node_id == test_node.id
        ).all()

        # 3. Verify
        assert len(data) == 24
        total_co2 = sum(d.kg_co2 for d in data)
        assert total_co2 == pytest.approx(12.0, rel=0.01)

    def test_full_rule_workflow(self, db: Session, test_node: Node):
        """Test complete rule workflow."""
        # 1. Create rule
        rule_data = SelfHealRuleCreate(
            metric="cpu",
            comparator=">",
            threshold=75.0,
            duration_min=5,
            action="restart_service",
            target="nginx",
            enabled=True,
        )
        rule = heal_service.create_rule(db, rule_data)

        # 2. Track execution
        heal_service.track_rule_execution(
            db,
            rule_id=rule.id,
            node_id=test_node.id,
            metric_value=85.5,
            action_taken="restart_service",
            success=True,
            before_value=85.5,
            after_value=45.2,
        )

        # 3. Get stats
        stats = heal_service.track_remediation_success(db, rule.id)

        # 4. Verify
        assert stats["total_executions"] == 1
        assert stats["successful"] == 1
        assert stats["success_rate"] == 100.0

    def test_full_demand_response_workflow(self, db: Session, test_nodes: list):
        """Test complete demand response workflow."""
        # 1. Add carbon data
        now = datetime.utcnow()
        for node in test_nodes:
            for hour in range(24):
                carbon = CarbonData(
                    node_id=node.id,
                    timestamp=now - timedelta(hours=24-hour),
                    kg_co2=0.5,
                    power_watts=150,
                    grid_intensity=342 if hour < 12 else 450,
                    region="IN-WE",
                )
                db.add(carbon)
        db.commit()

        # 2. Generate suggestions
        suggestions = dr_service.generate_suggestions(db)

        # 3. Accept one
        if suggestions:
            dr_service.accept_suggestion(db, suggestions[0].id)

        # 4. Get stats
        stats = dr_service.get_demand_response_stats(db)

        # 5. Verify
        assert stats["total_suggestions"] > 0
        assert stats["accepted"] > 0
