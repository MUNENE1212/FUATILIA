# Test Specifications for Phase 0 Critical Financial Fixes

**Document Version:** 1.0
**Date:** 2026-02-19
**Status:** COMPLETE - Ready for Implementation

---

## Overview

This document describes the comprehensive test specifications for the Phase 0 critical financial fixes in SmartBiz v2. These tests are written using **Test-Driven Development (TDD)** principles - they are designed to FAIL initially and will pass once the features are implemented.

---

## Test Structure

```
backend/tests/
├── __init__.py
├── conftest.py                          # Shared fixtures and test utilities
├── run_tests.py                         # Test runner script
│
├── unit/
│   ├── __init__.py
│   ├── test_p0_1_sales_cash_transactions.py   # P0-1 tests
│   ├── test_p0_2_refunds_withdrawals.py       # P0-2 tests
│   ├── test_p0_3_cash_reconciliation.py       # P0-3 tests
│   └── test_p0_4_unified_audit_log.py         # P0-4 tests
│
├── integration/
│   ├── __init__.py
│   └── test_financial_workflow.py             # Integration tests
│
└── e2e/
    └── (placeholder for E2E tests)
```

---

## Phase 0 Test Specifications

### P0-1: Sales Create Cash Transactions

**File:** `tests/unit/test_p0_1_sales_cash_transactions.py`

**Coverage Target:** 100% (Critical Financial Path)

#### Test Categories:

| Category | Tests | Purpose |
|----------|-------|---------|
| Happy Path | 4 | Core functionality - cash, mpesa, card, bank sales |
| Credit Sales | 1 | Verify credit sales don't create immediate transactions |
| Balance Integrity | 2 | Multi-sale balance chain, transaction consistency |
| Discounted Sales | 1 | Transaction uses final_amount, not subtotal |
| Error Handling | 2 | Rollback on failure, concurrent sales handling |
| Integration | 2 | Full flow, sale to withdrawal consistency |
| Edge Cases | 3 | Zero value, large amounts, fractional precision |

#### Key Test Cases:

1. **test_cash_sale_creates_deposit_transaction**
   - Verifies cash sale creates SALE_DEPOSIT transaction
   - Verifies account balance increased
   - Verifies transaction references sale

2. **test_mpesa_sale_creates_deposit_transaction**
   - Verifies M-Pesa sale creates transaction in M-Pesa account

3. **test_multiple_sales_balance_integrity**
   - CRITICAL: Verifies balance accuracy across multiple sales
   - Verifies balance_before/balance_after chain

4. **test_transaction_balance_chain_consistency**
   - CRITICAL: Ensures no money lost between transactions

---

### P0-2: Refunds Create Withdrawals

**File:** `tests/unit/test_p0_2_refunds_withdrawals.py`

**Coverage Target:** 100% (Critical Financial Path)

#### Test Categories:

| Category | Tests | Purpose |
|----------|-------|---------|
| Happy Path | 4 | Full refund, partial refund, mpesa refund |
| Balance Integrity | 2 | Refund maintains integrity, multiple refunds chain |
| Validation | 3 | Cannot over-refund, double refund, insufficient funds |
| Stock Restoration | 1 | Refund restores inventory |
| Integration | 1 | Complete refund flow with audit trail |
| Edge Cases | 3 | Zero refund, payment method change, concurrent |

#### Key Test Cases:

1. **test_full_refund_creates_withdrawal_transaction**
   - Verifies refund creates WITHDRAWAL transaction
   - Verifies balance decreased
   - Verifies original sale marked as REFUNDED

2. **test_refund_maintains_balance_integrity**
   - CRITICAL: Balance returns to original after full refund

3. **test_cannot_refund_more_than_original**
   - Validation: Prevents over-refund fraud

---

### P0-3: Daily Cash Reconciliation

**File:** `tests/unit/test_p0_3_cash_reconciliation.py`

**Coverage Target:** 100% (Critical Financial Path)

#### Test Categories:

| Category | Tests | Purpose |
|----------|-------|---------|
| Happy Path | 4 | Create record, calculate variance, flag discrepancy |
| Balance Verification | 2 | Verify from transactions, detect inconsistency |
| Date Range | 2 | Query by date range, by account |
| Variance Calculation | 3 | Positive, negative, zero balance |
| Audit Trail | 2 | Record who performed, verification process |
| Integration | 2 | Full day reconciliation, after refund |
| Reconciliation Types | 2 | Shift, period types |
| Edge Cases | 3 | Negative balance, multiple same day, large balance |

#### Key Test Cases:

1. **test_reconciliation_flags_discrepancy_over_threshold**
   - Verifies > 1% variance flagged as "discrepancy_found"

2. **test_verify_balance_from_transactions**
   - CRITICAL: Recalculates balance from transaction history
   - Detects balance corruption

3. **test_full_day_reconciliation_flow**
   - Complete workflow: sales -> transactions -> reconciliation

---

### P0-4: Unified Audit Log Endpoint

**File:** `tests/unit/test_p0_4_unified_audit_log.py`

**Coverage Target:** 80%

#### Test Categories:

| Category | Tests | Purpose |
|----------|-------|---------|
| Log Creation | 3 | Create event, related entities, metadata |
| Filtering | 5 | Event type, date range, user, account, combined |
| Pagination | 3 | Default limit, custom limit, offset |
| Sorting | 1 | Date descending |
| Tenant Isolation | 1 | Multi-tenant data isolation |
| Completeness | 4 | Sale creates log, immutability |
| Event Types | 3 | Sale, cash transaction, reconciliation events |
| Performance | 2 | Query performance, index usage |

#### Key Test Cases:

1. **test_filter_by_event_type**
   - Verifies filtering returns only matching events

2. **test_pagination_custom_limit**
   - Verifies pagination works correctly

3. **test_combined_filters**
   - Verifies multiple filters work together

---

## Shared Fixtures (conftest.py)

### Database Fixtures

| Fixture | Purpose |
|---------|---------|
| `db_session` | Fresh database session for each test |
| `clean_db` | Clean database session |

### Entity Fixtures

| Fixture | Purpose |
|---------|---------|
| `test_tenant` | Test tenant |
| `test_organization` | Test organization |
| `test_user` | Standard test user (cashier) |
| `test_manager` | Manager user for approvals |
| `test_cash_account` | Cash box account |
| `test_mpesa_account` | M-Pesa account |
| `test_bank_account` | Bank account |
| `test_product` | Single test product |
| `test_products` | Multiple test products |
| `test_customer` | Test customer |
| `test_sale` | Pre-created completed sale |

### Utility Functions

| Function | Purpose |
|----------|---------|
| `assert_decimal_equal()` | Compare decimals with tolerance |
| `assert_balance_integrity()` | CRITICAL: Verify account balance matches transactions |

### Test Builders

| Builder | Purpose |
|---------|---------|
| `SaleDataBuilder` | Fluent builder for sale test data |
| `ReconciliationDataBuilder` | Fluent builder for reconciliation test data |

---

## Running Tests

### Run All P0 Tests

```bash
cd backend
python tests/run_tests.py
```

### Run Specific P0 Tests

```bash
# P0-1: Sales Create Cash Transactions
python tests/run_tests.py --p0-1

# P0-2: Refunds Create Withdrawals
python tests/run_tests.py --p0-2

# P0-3: Daily Cash Reconciliation
python tests/run_tests.py --p0-3

# P0-4: Unified Audit Log
python tests/run_tests.py --p0-4
```

### Run with Coverage

```bash
python tests/run_tests.py --coverage
```

### Run Unit Tests Only

```bash
python tests/run_tests.py --unit
```

### Run Integration Tests Only

```bash
python tests/run_tests.py --integration
```

### Direct pytest Commands

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=term-missing --cov-report=html

# Run specific test file
pytest tests/unit/test_p0_1_sales_cash_transactions.py -v

# Run specific test
pytest tests/unit/test_p0_1_sales_cash_transactions.py::TestP01_SalesCreateCashTransactions::test_cash_sale_creates_deposit_transaction -v

# Run with markers
pytest tests/ -m financial -v
```

---

## Quality Gates

These tests enforce the following quality gates:

### Gate 1: All Tests Pass (100%)
```
pytest tests/ -v --tb=short
```
If ANY test fails: **BLOCK** - Implementation incomplete

### Gate 2: Coverage Thresholds
```
pytest tests/ --cov=app --cov-report=term-missing
```

| Category | Target | Status |
|----------|--------|--------|
| Overall | 80% | Required |
| Financial (P0-1, P0-2) | 100% | Required |
| Reconciliation (P0-3) | 100% | Required |
| Audit Log (P0-4) | 80% | Required |

### Gate 3: Critical Path Tests

All tests marked as "CRITICAL" in the test files MUST pass:
- Balance integrity tests
- Transaction chain tests
- Variance calculation tests
- Balance verification tests

---

## Test Data Patterns

### Arrange-Act-Assert Pattern

All tests follow the AAA pattern:

```python
async def test_example(self, db_session, test_cash_account):
    # Arrange - Set up test data
    initial_balance = test_cash_account.current_balance
    sale_amount = Decimal("100.00")

    # Act - Perform the action being tested
    sale = await SaleService.create(...)

    # Assert - Verify the expected outcome
    assert sale.final_amount == sale_amount
    assert test_cash_account.current_balance == initial_balance + sale_amount
```

### Financial Precision Testing

```python
# Always use Decimal for financial calculations
from decimal import Decimal

# Use assert_decimal_equal for comparisons with tolerance
assert_decimal_equal(actual, expected, tolerance=Decimal("0.01"))
```

### Balance Integrity Verification

```python
# CRITICAL: Always verify balance integrity
assert_balance_integrity(account, transactions)
```

---

## Implementation Notes

### Expected Test Status

- **Before Implementation:** All tests FAIL
- **After Implementation:** All tests PASS

### Tests Currently Skipped

Some tests are marked with `pytest.skip()` and require:

1. **Concurrent testing infrastructure** - For thread safety tests
2. **API endpoint implementation** - For HTTP response tests
3. **Security/RBAC implementation** - For immutability tests
4. **Business rule decisions** - For edge cases

### Adding New Tests

When adding new tests:

1. Follow the existing naming convention: `test_<scenario>_<expected_behavior>`
2. Use appropriate fixtures from conftest.py
3. Add docstrings explaining the test purpose
4. Mark critical financial tests with comment: `# CRITICAL`
5. Use Decimal for all financial amounts

---

## Conclusion

These test specifications provide comprehensive coverage for the Phase 0 critical financial fixes. They are designed to:

1. **Ensure correctness** of all financial calculations
2. **Prevent regressions** through automated testing
3. **Document expected behavior** through test names and docstrings
4. **Enforce quality** through coverage thresholds

The tests should be run frequently during implementation to ensure all features work correctly and financial integrity is maintained.
