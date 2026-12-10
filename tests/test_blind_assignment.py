
import pytest

from datetime import datetime, timedelta, timezone

from backend.release.blind_assignment import (
    BlindAssignment
)


@pytest.fixture
def setup_assignment():

    release_at = datetime(
        2030, 1, 1, 9, 0,
        tzinfo=timezone.utc
    )

    clock = [
        release_at - timedelta(minutes=15)
    ]

    assignment = BlindAssignment(
        release_at,
        clock=lambda: clock[0]
    )

    papers = [
        f"P{i:04d}"
        for i in range(1, 501)
    ]

    return assignment, papers, clock, release_at


def test_all_500_centres_assigned(setup_assignment):

    assignment, papers, _, _ = setup_assignment

    status = assignment.generate(papers)

    allocated = [
        assignment.paper_for(f"C{i:03d}")
        for i in range(1, 501)
    ]

    assert status["assigned_centres"] == 500
    assert status["unique_papers"] == 500
    assert len(set(allocated)) == 500
    assert set(allocated) == set(papers)


def test_early_assignment_denied(setup_assignment):

    assignment, papers, clock, release_at = setup_assignment

    clock[0] = release_at - timedelta(minutes=31)

    with pytest.raises(PermissionError):
        assignment.generate(papers)


def test_assignment_at_window_open(setup_assignment):

    assignment, papers, clock, release_at = setup_assignment

    clock[0] = release_at - timedelta(minutes=30)

    status = assignment.generate(papers)

    assert status["status"] == "ASSIGNED"


def test_assignment_at_release_denied(setup_assignment):

    assignment, papers, clock, release_at = setup_assignment

    clock[0] = release_at

    with pytest.raises(PermissionError):
        assignment.generate(papers)


def test_duplicate_papers_rejected(setup_assignment):

    assignment, papers, _, _ = setup_assignment

    papers[-1] = papers[0]

    with pytest.raises(ValueError):
        assignment.generate(papers)


def test_reassignment_denied(setup_assignment):

    assignment, papers, _, _ = setup_assignment

    assignment.generate(papers)

    with pytest.raises(PermissionError):
        assignment.generate(papers)


def test_lookup_before_assignment_denied(setup_assignment):

    assignment, _, _, _ = setup_assignment

    with pytest.raises(PermissionError):
        assignment.paper_for("C001")


def test_invalid_centre_rejected(setup_assignment):

    assignment, papers, _, _ = setup_assignment

    assignment.generate(papers)

    with pytest.raises(ValueError):
        assignment.paper_for("C999")


def test_status_does_not_expose_mapping(setup_assignment):

    assignment, papers, _, _ = setup_assignment

    status = assignment.generate(papers)

    assert "assignments" not in status
    assert "mapping" not in status
    assert "C001" not in str(status)
    assert "P0001" not in str(status)
