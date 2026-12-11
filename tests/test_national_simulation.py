
import secrets
import pytest

from datetime import timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey
)

from backend.security.authentication import GhostIdentity, Role
from backend.security.encryption import GhostVault
from backend.security.secure_release import SecureReleaseEngine
from backend.release.blind_assignment import BlindAssignment
from backend.release.verifiable_assignment import VerifiableAssignment
from backend.release.release_manager import ReleaseManager
from backend.offline.blackout_mode import BlackoutMode

from test_secure_release import setup_release, submit
from test_blackout_mode import CONTEXT


def test_national_simulation(request, monkeypatch):

    # Obtain synthetic setup keys from the existing test fixture.
    setup_keys = {}

    original = SecureReleaseEngine.seal_for_setup

    def capture(self, paper_key, master_secret, epoch_key):

        setup_keys["master"] = master_secret
        setup_keys["epoch"] = epoch_key

        return original(
            self, paper_key, master_secret, epoch_key
        )

    with monkeypatch.context() as patch:

        patch.setattr(
            SecureReleaseEngine,
            "seal_for_setup",
            capture
        )

        data = request.getfixturevalue("setup_release")

    release_at = data["release_at"]
    engine = data["engine"]

    centre_ids = [
        f"C{i:03d}" for i in range(1, 501)
    ]

    paper_ids = [
        f"P{i:04d}" for i in range(1, 501)
    ]

    online_centres = centre_ids[:400]
    offline_centres = centre_ids[400:]

    identity = GhostIdentity()

    authority_password = secrets.token_urlsafe(24)

    identity.create_user(
        "authority",
        authority_password,
        Role.AUTHORITY
    )

    authority_token = identity.login(
        "authority",
        authority_password
    )

    assignment = BlindAssignment(
        release_at,
        clock=lambda: data["clock"][0]
    )

    assignment.generate(paper_ids)

    assignment_key = Ed25519PrivateKey.generate()
    qr_key = Ed25519PrivateKey.generate()
    offline_signing_key = Ed25519PrivateKey.generate()

    verifier = VerifiableAssignment(
        assignment,
        CONTEXT,
        assignment_key
    )

    packages = {}
    wrapped_keys = {}
    expected_papers = {}
    centre_keys = {}
    online_sessions = {}
    local_clients = {}
    paper_keys = set()

    print("\nGHOST PAPER | NATIONAL SIMULATION")
    print("Preparing 500 encrypted papers...")

    for centre_id in centre_ids:

        paper_id = assignment.paper_for(centre_id)

        plaintext = (
            f"PHANTOM SYNTHETIC EXAM | {paper_id}"
        ).encode("utf-8")

        paper_key = GhostVault.generate_key()

        paper_keys.add(paper_key)

        packages[paper_id] = BlackoutMode.prepare_package(
            plaintext,
            paper_id,
            1,
            CONTEXT,
            paper_key
        )

        wrapped_keys[paper_id] = engine.seal_for_setup(
            paper_key,
            setup_keys["master"],
            setup_keys["epoch"]
        )

        expected_papers[paper_id] = plaintext

        username = f"admin{centre_id[1:]}"
        password = secrets.token_urlsafe(24)

        identity.create_user(
            username,
            password,
            Role.CENTRE_ADMIN,
            centre_id
        )

        if centre_id in online_centres:

            online_sessions[centre_id] = identity.login(
                username, password
            )

        else:

            local_identity = GhostIdentity()

            local_identity.create_user(
                username,
                password,
                Role.CENTRE_ADMIN,
                centre_id
            )

            local_clients[centre_id] = (
                local_identity,
                local_identity.login(username, password)
            )

            centre_keys[centre_id] = GhostVault.generate_key()

    assert len(packages) == 500
    assert len(paper_keys) == 500
    assert len(online_sessions) == 400
    assert len(local_clients) == 100

    expires_at = release_at + timedelta(hours=3)

    manager = ReleaseManager(
        identity=identity,
        engine=engine,
        assignment=assignment,
        verifier=verifier,
        assignment_public_key=assignment_key.public_key(),
        qr_signing_key=qr_key,
        context=CONTEXT,
        version=1,
        packages=packages,
        wrapped_keys=wrapped_keys,
        expires_at=expires_at,
        clock=lambda: data["clock"][0]
    )

    qr_tokens = {
        centre_id: manager.issue_qr(
            authority_token, centre_id
        )
        for centre_id in centre_ids
    }

    assert len(set(qr_tokens.values())) == 500

    def issue_offline(centre_id):

        paper_id = assignment.paper_for(centre_id)

        return BlackoutMode.issue_token(
            identity,
            authority_token,
            centre_id,
            packages[paper_id],
            CONTEXT,
            assignment,
            engine,
            wrapped_keys,
            centre_keys,
            offline_signing_key,
            expires_at
        )

    # Obtain the required trustee approvals.
    for i in range(1, 4):
        submit(data, i)

    # Even with trustee approval, early release must fail.
    print("Testing premature access protection...")

    early_denied = 0

    for centre_id in online_centres:

        with pytest.raises(PermissionError):

            manager.retrieve_paper(
                online_sessions[centre_id],
                qr_tokens[centre_id]
            )

        early_denied += 1

    for centre_id in offline_centres:

        with pytest.raises(PermissionError):
            issue_offline(centre_id)

        early_denied += 1

    assert early_denied == 500

    # Advance the simulated examination clock.
    data["clock"][0] = release_at

    print("Release time reached.")
    print("Testing 400 online centres...")

    online_success = 0

    for centre_id in online_centres:

        paper_id = assignment.paper_for(centre_id)

        paper = manager.retrieve_paper(
            online_sessions[centre_id],
            qr_tokens[centre_id]
        )

        assert paper == expected_papers[paper_id]

        online_success += 1

    print("Testing 100 offline centres...")

    offline_success = 0
    offline_tokens = {}
    token_sizes = []

    for centre_id in offline_centres:

        paper_id = assignment.paper_for(centre_id)

        token = issue_offline(centre_id)

        offline_tokens[centre_id] = token

        size = (
            len(token.encode("ascii"))
            if isinstance(token, str)
            else len(token)
        )

        token_sizes.append(size)

        assert size <= 200

        local_identity, session = local_clients[centre_id]

        paper = BlackoutMode.open_offline(
            local_identity,
            session,
            token,
            centre_id,
            packages[paper_id],
            CONTEXT,
            centre_keys[centre_id],
            offline_signing_key.public_key(),
            now=release_at
        )

        assert paper == expected_papers[paper_id]

        offline_success += 1

    # Cross-centre access must be rejected.
    with pytest.raises(PermissionError):

        manager.retrieve_paper(
            online_sessions["C002"],
            qr_tokens["C001"]
        )

    other_identity, other_session = local_clients["C402"]

    with pytest.raises(PermissionError):

        BlackoutMode.open_offline(
            other_identity,
            other_session,
            offline_tokens["C401"],
            "C402",
            packages[assignment.paper_for("C401")],
            CONTEXT,
            centre_keys["C402"],
            offline_signing_key.public_key(),
            now=release_at
        )

    assert online_success == 400
    assert offline_success == 100
    assert online_success + offline_success == 500

    print("\n====================================")
    print("PHANTOM NATIONAL SIMULATION REPORT")
    print("====================================")
    print(f"Total centres          : {len(centre_ids)}")
    print(f"Encrypted papers       : {len(packages)}")
    print(f"Unique paper keys      : {len(paper_keys)}")
    print(f"Unique QR credentials  : {len(set(qr_tokens.values()))}")
    print(f"Online releases        : {online_success}/400")
    print(f"Offline releases       : {offline_success}/100")
    print(f"Premature access denied: {early_denied}/500")
    print(f"Maximum offline token  : {max(token_sizes)} bytes")
    print("Cross-centre protection: PASSED")
    print("Simulation status      : SUCCESS")
    print("====================================")
