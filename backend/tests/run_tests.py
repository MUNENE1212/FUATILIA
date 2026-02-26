#!/usr/bin/env python3
"""
Test Runner Script for SmartBiz v2 Phase 0 Tests

This script provides convenient ways to run different test suites
and generate coverage reports.

Usage:
    python tests/run_tests.py              # Run all P0 tests
    python tests/run_tests.py --unit       # Run only unit tests
    python tests/run_tests.py --p0-1       # Run P0-1 tests (sales-cash)
    python tests/run_tests.py --coverage   # Run with coverage report
    python tests/run_tests.py --verbose    # Run with verbose output
"""

import subprocess
import sys
import os
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent
TESTS_DIR = PROJECT_ROOT / "tests"


def run_command(cmd: list[str]) -> int:
    """Run a command and return exit code."""
    print(f"\nRunning: {' '.join(cmd)}\n")
    result = subprocess.run(cmd, cwd=PROJECT_ROOT)
    return result.returncode


def run_all_p0_tests(verbose: bool = False, coverage: bool = False) -> int:
    """Run all Phase 0 tests."""
    cmd = ["pytest", "tests/unit/test_p0_*.py", "tests/integration/test_financial_workflow.py"]

    if verbose:
        cmd.append("-vv")
    if coverage:
        cmd.extend([
            "--cov=app/modules/financial",
            "--cov=app/modules/sales",
            "--cov-report=term-missing",
            "--cov-report=html:htmlcov_p0",
        ])

    return run_command(cmd)


def run_unit_tests(verbose: bool = False) -> int:
    """Run all unit tests."""
    cmd = ["pytest", "tests/unit/", "-v" if verbose else "-v"]
    return run_command(cmd)


def run_integration_tests(verbose: bool = False) -> int:
    """Run all integration tests."""
    cmd = ["pytest", "tests/integration/", "-v" if verbose else "-v"]
    return run_command(cmd)


def run_p0_1_tests(verbose: bool = False) -> int:
    """Run P0-1: Sales Create Cash Transactions tests."""
    cmd = ["pytest", "tests/unit/test_p0_1_sales_cash_transactions.py", "-v"]
    return run_command(cmd)


def run_p0_2_tests(verbose: bool = False) -> int:
    """Run P0-2: Refunds Create Withdrawals tests."""
    cmd = ["pytest", "tests/unit/test_p0_2_refunds_withdrawals.py", "-v"]
    return run_command(cmd)


def run_p0_3_tests(verbose: bool = False) -> int:
    """Run P0-3: Daily Cash Reconciliation tests."""
    cmd = ["pytest", "tests/unit/test_p0_3_cash_reconciliation.py", "-v"]
    return run_command(cmd)


def run_p0_4_tests(verbose: bool = False) -> int:
    """Run P0-4: Unified Audit Log tests."""
    cmd = ["pytest", "tests/unit/test_p0_4_unified_audit_log.py", "-v"]
    return run_command(cmd)


def run_with_coverage() -> int:
    """Run all tests with coverage report."""
    cmd = [
        "pytest",
        "tests/",
        "--cov=app",
        "--cov-report=term-missing",
        "--cov-report=html:htmlcov",
        "--cov-fail-under=80",
        "-v",
    ]
    return run_command(cmd)


def run_financial_tests_only() -> int:
    """Run only financial/critical path tests."""
    cmd = [
        "pytest",
        "tests/",
        "-m", "financial",
        "-v",
    ]
    return run_command(cmd)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Run SmartBiz v2 Phase 0 tests",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python tests/run_tests.py              # Run all P0 tests
    python tests/run_tests.py --unit       # Run only unit tests
    python tests/run_tests.py --p0-1       # Run P0-1 tests (sales-cash)
    python tests/run_tests.py --p0-2       # Run P0-2 tests (refunds)
    python tests/run_tests.py --p0-3       # Run P0-3 tests (reconciliation)
    python tests/run_tests.py --p0-4       # Run P0-4 tests (audit log)
    python tests/run_tests.py --coverage   # Run with coverage report
    python tests/run_tests.py --verbose    # Run with verbose output
    python tests/run_tests.py --integration # Run integration tests
        """
    )

    parser.add_argument("--unit", action="store_true", help="Run unit tests only")
    parser.add_argument("--integration", action="store_true", help="Run integration tests only")
    parser.add_argument("--p0-1", action="store_true", help="Run P0-1 tests (sales-cash)")
    parser.add_argument("--p0-2", action="store_true", help="Run P0-2 tests (refunds)")
    parser.add_argument("--p0-3", action="store_true", help="Run P0-3 tests (reconciliation)")
    parser.add_argument("--p0-4", action="store_true", help="Run P0-4 tests (audit log)")
    parser.add_argument("--coverage", action="store_true", help="Run with coverage report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--financial", action="store_true", help="Run financial tests only")

    args = parser.parse_args()

    # Determine which tests to run
    if args.unit:
        return run_unit_tests(args.verbose)
    elif args.integration:
        return run_integration_tests(args.verbose)
    elif args.p0_1:
        return run_p0_1_tests(args.verbose)
    elif args.p0_2:
        return run_p0_2_tests(args.verbose)
    elif args.p0_3:
        return run_p0_3_tests(args.verbose)
    elif args.p0_4:
        return run_p0_4_tests(args.verbose)
    elif args.coverage:
        return run_with_coverage()
    elif args.financial:
        return run_financial_tests_only()
    else:
        return run_all_p0_tests(args.verbose, args.coverage)


if __name__ == "__main__":
    sys.exit(main())
