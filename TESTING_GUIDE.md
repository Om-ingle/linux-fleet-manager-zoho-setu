# Testing Guide - Linux Fleet Manager

## Overview

This guide covers testing the Linux Fleet Manager backend API. The test suite includes:

- **Unit Tests** - Individual function testing
- **Integration Tests** - End-to-end workflow testing
- **API Tests** - HTTP endpoint testing

## Test Structure

```
backend/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures and configuration
│   ├── test_carbon.py           # Carbon accounting tests
│   ├── test_predictions.py      # Prediction tests
│   ├── test_integration.py      # Integration tests (NEW)
│   └── test_*.py                # Other test modules
├── pytest.ini                   # Pytest configuration (NEW)
└── requirements.txt             # Dependencies
```

## Installation

### 1. Install Test Dependencies

```bash
cd /home/om/linux-fleet-manager/backend
pip install pytest pytest-cov pytest-asyncio
```

### 2. Verify Installation

```bash
pytest --version
```

## Running Tests

### Run All Tests

```bash
pytest tests/ -v
```

### Run Specific Test File

```bash
pytest tests/test_integration.py -v
```

### Run Specific Test Class

```bash
pytest tests/test_integration.py::TestPredictions -v
```

### Run Specific Test

```bash
pytest tests/test_integration.py::TestPredictions::test_create_prediction -v
```

### Run with Coverage

```bash
pytest tests/ --cov=app --cov-report=html
```

### Run Only Integration Tests

```bash
pytest tests/test_integration.py -v -m integration
```

## Test Coverage

### Current Test Suite

**test_integration.py** includes:

#### Prediction Tests (3 tests)
- ✅ `test_create_prediction` - Create and verify prediction
- ✅ `test_prediction_history` - Track prediction history
- ✅ `test_dismiss_prediction` - Dismiss prediction

#### Carbon Tests (3 tests)
- ✅ `test_record_carbon_data` - Record carbon data
- ✅ `test_carbon_trend_analysis` - Analyze carbon trends
- ✅ `test_carbon_per_node` - Calculate per-node carbon

#### Self-Healing Rules Tests (8 tests)
- ✅ `test_validate_rule_valid` - Validate valid rule
- ✅ `test_validate_rule_invalid_metric` - Reject invalid metric
- ✅ `test_validate_rule_invalid_threshold` - Reject invalid threshold
- ✅ `test_create_rule` - Create rule
- ✅ `test_rule_execution_history` - Track rule execution
- ✅ `test_remediation_success_tracking` - Track success rate
- ✅ `test_rule_templates` - Get templates
- ✅ `test_create_rule_from_template` - Create from template
- ✅ `test_conflict_detection` - Detect conflicting rules

#### Demand Response Tests (5 tests)
- ✅ `test_generate_suggestions` - Generate suggestions
- ✅ `test_accept_suggestion` - Accept suggestion
- ✅ `test_schedule_suggestion` - Schedule suggestion
- ✅ `test_dismiss_suggestion` - Dismiss suggestion
- ✅ `test_demand_response_stats` - Get statistics

#### Background Jobs Tests (3 tests)
- ✅ `test_job_run_creation` - Create job run
- ✅ `test_job_run_with_error` - Record failed job
- ✅ `test_job_history_query` - Query job history

#### Integration Tests (5 tests)
- ✅ `test_full_prediction_workflow` - End-to-end prediction
- ✅ `test_full_carbon_workflow` - End-to-end carbon
- ✅ `test_full_rule_workflow` - End-to-end rules
- ✅ `test_full_demand_response_workflow` - End-to-end demand response

**Total: 30+ tests**

## Test Database

Tests use an in-memory SQLite database (`sqlite:///:memory:`) for speed and isolation.

### Database Setup

```python
# conftest.py handles automatic setup/teardown
@pytest.fixture(scope="function")
def db(engine):
    """Get test database session."""
    # Creates fresh database for each test
    # Rolls back after test completes
    yield session
```

### Fixtures Available

```python
# Use in any test
def test_something(db, test_node, test_nodes):
    # db - Database session
    # test_node - Single test node
    # test_nodes - List of 5 test nodes
    pass
```

## Writing New Tests

### Example: Test a New Feature

```python
def test_new_feature(db: Session, test_node: Node):
    """Test description."""
    # 1. Setup
    data = SomeModel(...)
    db.add(data)
    db.commit()
    
    # 2. Execute
    result = some_function(db, data.id)
    
    # 3. Assert
    assert result is not None
    assert result.status == "expected"
```

### Test Naming Convention

- `test_<feature>_<scenario>` - e.g., `test_rule_validation_invalid_metric`
- `test_<feature>_<action>` - e.g., `test_suggestion_accept`
- `test_full_<workflow>` - e.g., `test_full_prediction_workflow`

### Assertions

```python
# Basic assertions
assert value == expected
assert value is not None
assert len(list) > 0

# Approximate equality (for floats)
assert value == pytest.approx(expected, rel=0.01)

# Exception handling
with pytest.raises(ValueError):
    function_that_raises()
```

## Test Execution Examples

### Example 1: Run All Tests

```bash
$ pytest tests/ -v

tests/test_integration.py::TestPredictions::test_create_prediction PASSED
tests/test_integration.py::TestPredictions::test_prediction_history PASSED
tests/test_integration.py::TestCarbon::test_record_carbon_data PASSED
...
======================== 30 passed in 2.34s ========================
```

### Example 2: Run with Coverage

```bash
$ pytest tests/ --cov=app --cov-report=html

======================== 30 passed in 2.45s ========================
Name                          Stmts   Miss  Cover
---------------------------------------------------
app/services/predictions.py      45      2    95%
app/services/carbon.py           52      3    94%
app/services/self_healing.py     78      4    95%
app/services/demand_response.py  65      2    97%
---------------------------------------------------
TOTAL                           240      11   95%
```

### Example 3: Run Specific Test Class

```bash
$ pytest tests/test_integration.py::TestSelfHealingRules -v

tests/test_integration.py::TestSelfHealingRules::test_validate_rule_valid PASSED
tests/test_integration.py::TestSelfHealingRules::test_validate_rule_invalid_metric PASSED
tests/test_integration.py::TestSelfHealingRules::test_create_rule PASSED
tests/test_integration.py::TestSelfHealingRules::test_rule_execution_history PASSED
tests/test_integration.py::TestSelfHealingRules::test_remediation_success_tracking PASSED
tests/test_integration.py::TestSelfHealingRules::test_rule_templates PASSED
tests/test_integration.py::TestSelfHealingRules::test_create_rule_from_template PASSED
tests/test_integration.py::TestSelfHealingRules::test_conflict_detection PASSED
======================== 8 passed in 0.45s ========================
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.12
      - run: pip install -r backend/requirements.txt pytest pytest-cov
      - run: pytest backend/tests/ --cov=app --cov-report=xml
      - uses: codecov/codecov-action@v2
```

## Test Metrics

### Coverage Goals

- **Overall**: > 90%
- **Services**: > 95%
- **Routers**: > 85%
- **Models**: > 80%

### Performance Goals

- **All tests**: < 5 seconds
- **Single test**: < 500ms
- **Integration test**: < 1 second

## Troubleshooting

### Tests Fail with "ModuleNotFoundError"

**Solution**: Install dependencies
```bash
pip install -r backend/requirements.txt
```

### Tests Fail with "Database locked"

**Solution**: Use in-memory database (already configured in conftest.py)

### Tests Fail with "Import error"

**Solution**: Run from backend directory
```bash
cd backend
pytest tests/
```

### Slow Tests

**Solution**: Check for:
- Unnecessary database queries
- Missing indexes
- Large test data sets

## Best Practices

1. **Isolate Tests** - Each test should be independent
2. **Use Fixtures** - Reuse common setup code
3. **Test Edge Cases** - Invalid input, empty data, etc.
4. **Mock External Services** - Don't call real APIs
5. **Keep Tests Fast** - Use in-memory database
6. **Clear Assertions** - Make failures obvious
7. **Document Tests** - Explain what's being tested

## Next Steps

### Add More Tests

- [ ] API endpoint tests (using FastAPI TestClient)
- [ ] Error handling tests
- [ ] Performance tests
- [ ] Load tests

### Improve Coverage

- [ ] Add tests for error paths
- [ ] Add tests for edge cases
- [ ] Add tests for concurrent operations

### Automate Testing

- [ ] Set up GitHub Actions
- [ ] Add pre-commit hooks
- [ ] Add code coverage reporting

## References

- [Pytest Documentation](https://docs.pytest.org/)
- [SQLAlchemy Testing](https://docs.sqlalchemy.org/en/14/orm/session_basics.html#using-sessions-with-events)
- [FastAPI Testing](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
