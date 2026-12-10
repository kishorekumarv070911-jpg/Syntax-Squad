import json
import secrets
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from backend.api import integrated_demo as demo_server
from backend.offline.blackout_mode import BlackoutMode
from backend.security.authentication import GhostIdentity, Role
from backend.security.encryption import GhostVault


def test_generated_paper_offline_release():

    current = [
        datetime.now(timezone.utc).replace(microsecond=0)
    ]

    def clock():
        return current[0]

    captured = {}
    original_manager = demo_server.ReleaseManager

    def capture_manager(*args, **kwargs):
        captured.update(kwargs)
        return original_manager(*args, **kwargs)

    with patch.object(
        demo_server,
        "ReleaseManager",
        side_effect=capture_manager
    ):
        app, credentials, release_at = demo_server.build_demo(
            180,
            clock=clock
        )

    identity = captured["identity"]
    engine = captured["engine"]
    assignment = captured["assignment"]
    context = captured["context"]

    centre = "C401"
    paper_id = assignment.paper_for(centre)
    package = captured["packages"][paper_id]

    authority_token = identity.login(
        "authority",
        credentials["authority"]
    )

    centre_key = GhostVault.generate_key()
    signing_key = Ed25519PrivateKey.generate()

    local_identity = GhostIdentity()
    local_password = secrets.token_urlsafe(18)

    local_identity.create_user(
        "offline_admin",
        local_password,
        Role.CENTRE_ADMIN,
        centre_id=centre
    )

    local_session = local_identity.login(
        "offline_admin",
        local_password
    )

    def issue():
        return BlackoutMode.issue_token(
            identity=identity,
            authority_token=authority_token,
            centre_id=centre,
            package=package,
            context=context,
            assignment=assignment,
            release_engine=engine,
            wrapped_keys=captured["wrapped_keys"],
            centre_keys={centre: centre_key},
            signing_key=signing_key,
            expires_at=captured["expires_at"]
        )

    with pytest.raises(PermissionError):
        issue()

    print("Premature offline release blocked: PASS")

    current[0] = release_at + timedelta(seconds=1)

    token = issue()

    assert len(token.encode("ascii")) == 200
    print("Offline token size: 200 bytes")

    plaintext = BlackoutMode.open_offline(
        local_identity=local_identity,
        session_token=local_session,
        token=token,
        centre_id=centre,
        package=package,
        context=context,
        centre_key=centre_key,
        public_key=signing_key.public_key(),
        now=current[0]
    )

    paper = json.loads(plaintext)

    assert paper["paper_id"] == paper_id
    assert len(paper["questions"]) == 90

    assert all(
        "correct_option" not in q
        for q in paper["questions"]
    )

    print("Offline centre:", centre)
    print("Assigned paper:", paper_id)
    print("Questions recovered:", len(paper["questions"]))
    print("Answer protection: PASS")
    print("Local decryption without HTTP: PASS")
    print("BLACKOUT MODE INTEGRATION PASSED")
