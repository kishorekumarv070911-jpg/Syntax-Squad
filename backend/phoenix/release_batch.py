
import json

from backend.phoenix.authorization import (
    verify_recovery_approval
)

from backend.generation.integration import (
    external_paper_id,
    serialize_paper
)

from backend.generation.signed_dna import (
    canonical_bytes
)


def check_recovery_window(clock):

    now = clock()

    if type(now) is not int:
        raise ValueError("Invalid examination clock")

    if not -21600 <= now < -1800:
        raise PermissionError(
            "Recovery preparation window closed"
        )


def prepare_recovery_batch(
    *,
    approval,
    signature,
    authority_public_key,
    current_revision,
    clock,
    make_release_engine,
    master_secret,
    epoch_key,
    vault,
    blackout
):

    check_recovery_window(clock)

    if (
        type(current_revision) is not int
        or not 1 <= current_revision < 0xFFFFFFFF
    ):
        raise ValueError("Invalid release revision")

    for secret in (master_secret, epoch_key):

        if not isinstance(secret, bytes) or len(secret) != 32:
            raise ValueError("Invalid setup secret")

    approval = dict(approval)

    approval["active_papers"] = tuple(
        approval["active_papers"]
    )

    approval["proposed_papers"] = tuple(
        approval["proposed_papers"]
    )

    # Verify authority approval before encryption.

    verified = verify_recovery_approval(
        **approval,
        signature=signature,
        authority_public_key=authority_public_key
    )

    manifest = verified["manifest"]

    revision = current_revision + 1

    context = canonical_bytes({
        "schema": "ghost-recovery-release-v1",
        "exam_id": manifest["exam_id"],
        "release_revision": revision,
        "proposed_hash": manifest["proposed_hash"]
    })

    engine = make_release_engine(context)

    packages = {}
    wrapped_keys = {}
    paper_versions = {}

    for paper in approval["proposed_papers"]:

        pid = external_paper_id(
            paper.paper_id
        )

        payload = json.loads(
            serialize_paper(paper)
        )

        # Separate content version from release revision.

        payload["paper_version"] = paper.version
        payload["version"] = revision

        plaintext = canonical_bytes(payload)

        paper_key = vault.generate_key()

        package = blackout.prepare_package(
            plaintext,
            pid,
            revision,
            context,
            paper_key
        )

        wrapped_key = engine.seal_for_setup(
            paper_key,
            master_secret,
            epoch_key
        )

        if (
            package.paper_id != pid
            or package.version != revision
            or not package.ciphertext
            or not isinstance(wrapped_key, bytes)
            or not wrapped_key
        ):
            raise ValueError(
                "Invalid recovery package"
            )

        packages[pid] = package
        wrapped_keys[pid] = wrapped_key
        paper_versions[pid] = paper.version

    if len(packages) != 500:
        raise ValueError("Incomplete recovery batch")

    check_recovery_window(clock)

    return {
        "status": "PREPARED_NOT_ACTIVE",
        "release_revision": revision,
        "previous_revision": current_revision,
        "paper_count": len(packages),
        "affected_count": manifest["affected_count"],
        "context": context,
        "packages": packages,
        "wrapped_keys": wrapped_keys,
        "paper_versions": paper_versions,
        "release_engine": engine
    }
