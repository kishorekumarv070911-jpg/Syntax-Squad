
from secrets import randbits

from .base_papers import generate_base_papers
from .variants import generate_variants
from backend.fairness.irt import validate_fairness


ASSEMBLY_START = -6 * 60 * 60
ASSIGNMENT_START = -30 * 60


def check_assembly_access(clock, authorize):

    if authorize() is not True:
        raise PermissionError(
            'Assembly not authorized'
        )

    now = clock()

    if type(now) is not int:
        raise ValueError(
            'Invalid simulated clock'
        )

    if now < ASSEMBLY_START:
        raise PermissionError(
            'Premature paper assembly'
        )

    if now >= ASSIGNMENT_START:
        raise PermissionError(
            'Assembly window closed'
        )


def assemble_and_seal(
    *,
    clock,
    authorize,
    load_bank,
    seal_batch
):

    # Reject early or unauthorized requests.

    check_assembly_access(
        clock, authorize
    )

    # Access individual questions.

    bank = load_bank()

    # Generate papers only after authorization.

    bases, reserve = generate_base_papers(
        bank,
        seed=randbits(128)
    )

    papers = generate_variants(
        bank,
        bases,
        reserve,
        seed=randbits(128)
    )

    # Verify mathematical fairness.

    fairness = validate_fairness(papers)

    # Recheck authorization before encryption handoff.

    check_assembly_access(
        clock, authorize
    )

    # Trusted encryption integration interface.

    seal_batch(tuple(papers))

    # Return aggregate metrics only.

    return {
        'status': 'HANDOFF_COMPLETE',
        'paper_count': len(papers),
        'fairness_passed': fairness['passed'],
        'maximum_spread': max(
            level['spread']
            for level in fairness['levels']
        ),
    }
