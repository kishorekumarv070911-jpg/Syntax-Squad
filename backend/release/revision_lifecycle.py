"""PHANTOM | Secure examination revision lifecycle."""

import math
import secrets

from datetime import datetime, timezone
from threading import RLock

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from backend.security.authentication import Role
from backend.security.encryption import GhostVault
from backend.security.secret_sharing import GhostSecretSharing
from backend.security.secure_release import SecureReleaseEngine
from backend.security.time_lock import TrustedTimeService

from backend.release.blind_assignment import BlindAssignment
from backend.release.verifiable_assignment import VerifiableAssignment
from backend.release.release_manager import ReleaseManager
from backend.release.ghost_qr import GhostQR

from backend.offline.blackout_mode import BlackoutMode
from backend.phoenix.release_batch import prepare_recovery_batch


class RevisionLifecycle:
    """Single-process coordinator for active examination revisions."""

    def __init__(
        self,
        *,
        identity,
        exam_id,
        bank,
        bases,
        reserve,
        active_papers,
        initial_engine,
        initial_context,
        initial_packages,
        initial_wrapped_keys,
        trustee_public_keys,
        authority_public_key,
        release_at,
        expires_at,
        provision_shares,
        clock=None,
        offline_centre_keys=None,
        offline_signing_key=None
    ):
        if release_at.utcoffset() is None:
            raise ValueError("Release timezone required")

        if expires_at.utcoffset() is None:
            raise ValueError("Expiry timezone required")

        if expires_at <= release_at:
            raise ValueError("Invalid expiry")

        self._lock = RLock()
        self._suspended = False
        self._blocked_question_ids = frozenset()
        self._identity = identity
        self._exam_id = exam_id
        self._bank = tuple(bank)
        self._bases = tuple(bases)
        self._reserve = tuple(reserve)

        self._trustee_keys = dict(trustee_public_keys)
        self._authority_key = authority_public_key

        self._release_at = release_at
        self._expires_at = expires_at
        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

        # Trusted internal provisioning callback.
        # Never expose trustee shares through a public API.
        self._provision_shares = provision_shares

        if (offline_centre_keys is None) != (
            offline_signing_key is None
        ):
            raise ValueError("Incomplete offline configuration")

        self._offline_keys = dict(
            offline_centre_keys or {}
        )

        valid_centres = {
            f"C{i:03d}" for i in range(1, 501)
        }

        for centre, key in self._offline_keys.items():
            if centre not in valid_centres:
                raise ValueError("Invalid offline centre")

            if not isinstance(key, bytes) or len(key) != 32:
                raise ValueError("Invalid offline centre key")

        if len(set(self._offline_keys.values())) != len(
            self._offline_keys
        ):
            raise ValueError("Offline centre keys must be unique")

        self._offline_signing_key = offline_signing_key

        self._validate_batch(
            initial_packages,
            initial_wrapped_keys,
            1
        )

        if datetime.fromisoformat(
            initial_engine.get_status()["time_lock"]
            ["scheduled_release"]
        ) != release_at:
            raise ValueError("Initial release time mismatch")

        self._active = {
            "revision": 1,
            "papers": tuple(active_papers),
            "context": initial_context,
            "engine": initial_engine,
            "packages": dict(initial_packages),
            "wrapped_keys": dict(initial_wrapped_keys),
            "qr_key": Ed25519PrivateKey.generate(),
            "manager": None,
            "assignment": None
        }

    @staticmethod
    def _validate_batch(packages, wrapped_keys, revision):
        expected = {
            f"P{i:04d}" for i in range(1, 501)
        }

        if set(packages) != expected:
            raise ValueError("Incomplete paper batch")

        if set(wrapped_keys) != expected:
            raise ValueError("Incomplete wrapped key batch")

        for pid, package in packages.items():
            if (
                package.paper_id != pid
                or package.version != revision
                or not isinstance(package.ciphertext, bytes)
                or not package.ciphertext
            ):
                raise ValueError("Invalid package metadata")

            key = wrapped_keys[pid]

            if not isinstance(key, bytes) or not key:
                raise ValueError("Invalid wrapped key")

    def _relative_time(self):
        now = self._clock()

        if now.utcoffset() is None:
            raise ValueError("Invalid clock timezone")

        return math.floor(
            (now - self._release_at).total_seconds()
        )

    def _check_recovery_window(self):
        if not -21600 <= self._relative_time() < -1800:
            raise PermissionError(
                "Recovery preparation window closed"
            )

    @staticmethod
    def _normalize_question_ids(question_ids):
        if isinstance(question_ids, (str, bytes)):
            raise ValueError("Expected question ID collection")

        try:
            ids = frozenset(question_ids)
        except TypeError:
            raise ValueError("Invalid question IDs") from None

        if not ids or any(
            not isinstance(qid, str) or not qid
            for qid in ids
        ):
            raise ValueError("Invalid question IDs")

        return ids

    def suspend_examination(
        self, authority_token, *, compromised_ids
    ):
        """Block release following a confirmed security incident."""

        with self._lock:
            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            blocked = self._normalize_question_ids(
                compromised_ids
            )

            active_ids = {
                q.question_id
                for p in self._active["papers"]
                for q in p.questions
            }

            if not blocked <= active_ids:
                raise ValueError(
                    "Compromise does not match active papers"
                )

            self._blocked_question_ids |= blocked
            self._suspended = True

            return {
                "status": "SUSPENDED",
                "active_revision": self._active["revision"],
                "release_authorized": False
            }

    def _require_not_suspended(self):
        if self._suspended:
            raise PermissionError("Examination suspended")

    def activate_recovery(
        self,
        authority_token,
        *,
        proposed_papers,
        compromised_ids,
        signature
    ):
        """Verify and activate a complete encrypted revision."""

        with self._lock:
            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._check_recovery_window()

            old = self._active

            if old["assignment"] is not None:
                raise PermissionError(
                    "Assignment already finalized"
                )

            proposed_papers = tuple(proposed_papers)

            compromised_ids = self._normalize_question_ids(
                compromised_ids
            )

            active_ids = {
                q.question_id
                for p in old["papers"]
                for q in p.questions
            }

            pending_compromise = (
                self._blocked_question_ids & active_ids
            )

            if not pending_compromise <= compromised_ids:
                raise PermissionError(
                    "Recovery does not cover confirmed compromise"
                )

            proposed_ids = {
                q.question_id
                for p in proposed_papers
                for q in p.questions
            }

            if self._blocked_question_ids & proposed_ids:
                raise PermissionError(
                    "Previously compromised question detected"
                )

            master_secret = secrets.token_bytes(32)
            epoch_key = secrets.token_bytes(32)

            def make_engine(context):
                return SecureReleaseEngine(
                    self._identity,
                    self._trustee_keys,
                    context,
                    TrustedTimeService(
                        self._release_at,
                        epoch_key,
                        clock=self._clock
                    )
                )

            result = prepare_recovery_batch(
                approval={
                    "bank": self._bank,
                    "bases": self._bases,
                    "reserve": self._reserve,
                    "active_papers": old["papers"],
                    "proposed_papers": proposed_papers,
                    "compromised_ids": compromised_ids,
                    "exam_id": self._exam_id
                },
                signature=signature,
                authority_public_key=self._authority_key,
                current_revision=old["revision"],
                clock=self._relative_time,
                make_release_engine=make_engine,
                master_secret=master_secret,
                epoch_key=epoch_key,
                vault=GhostVault,
                blackout=BlackoutMode
            )

            revision = result["release_revision"]

            if revision != old["revision"] + 1:
                raise ValueError("Unexpected revision")

            self._validate_batch(
                result["packages"],
                result["wrapped_keys"],
                revision
            )

            candidate = {
                "revision": revision,
                "papers": proposed_papers,
                "context": result["context"],
                "engine": result["release_engine"],
                "packages": result["packages"],
                "wrapped_keys": result["wrapped_keys"],
                "qr_key": Ed25519PrivateKey.generate(),
                "manager": None,
                "assignment": None
            }

            shares = GhostSecretSharing.split(master_secret)

            self._check_recovery_window()

            # Provision fresh revision-specific trustee shares
            # through the trusted internal integration boundary.
            self._provision_shares(
                revision,
                candidate["context"],
                shares
            )

            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._check_recovery_window()

            # Single atomic reference switch under the lock.
            self._active = candidate
            self._blocked_question_ids |= compromised_ids
            self._suspended = False

            return {
                "status": "REVISION_ACTIVATED",
                "previous_revision": old["revision"],
                "active_revision": revision,
                "affected_count": result["affected_count"],
                "paper_count": len(candidate["packages"]),
                "assignment_status": "PENDING",
                "release_authorized": False
            }

    def finalize_assignment(self, authority_token):
        """Assign only the currently active revision."""

        with self._lock:
            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._require_not_suspended()

            active = self._active

            if active["assignment"] is not None:
                raise PermissionError(
                    "Assignment already finalized"
                )

            assignment = BlindAssignment(
                self._release_at,
                clock=self._clock
            )

            assignment.generate(
                list(active["packages"])
            )

            signing_key = Ed25519PrivateKey.generate()

            verifier = VerifiableAssignment(
                assignment,
                active["context"],
                signing_key
            )

            manager = ReleaseManager(
                identity=self._identity,
                engine=active["engine"],
                assignment=assignment,
                verifier=verifier,
                assignment_public_key=signing_key.public_key(),
                qr_signing_key=active["qr_key"],
                context=active["context"],
                version=active["revision"],
                packages=active["packages"],
                wrapped_keys=active["wrapped_keys"],
                expires_at=self._expires_at,
                clock=self._clock
            )

            if not -1800 <= self._relative_time() < 0:
                raise PermissionError(
                    "Assignment window closed"
                )

            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._active = {
                **active,
                "assignment": assignment,
                "manager": manager
            }

            return {
                **assignment.get_status(),
                "active_revision": active["revision"]
            }

    def issue_qr(self, authority_token, centre_id):
        with self._lock:
            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._require_not_suspended()

            if self._clock() >= self._expires_at:
                raise PermissionError("Examination expired")

            active = self._active

            return GhostQR.issue(
                centre_id,
                active["context"],
                active["revision"],
                self._release_at,
                self._expires_at,
                active["qr_key"]
            )

    def retrieve_paper(self, session_token, qr_token):
        with self._lock:
            self._identity.require_role(
                session_token, {Role.CENTRE_ADMIN}
            )

            self._require_not_suspended()

            manager = self._active["manager"]

            if manager is None:
                raise PermissionError(
                    "Assignment not finalized"
                )

            return manager.retrieve_paper(
                session_token, qr_token
            )

    def get_offline_package(
        self, authority_token, centre_id
    ):
        """Trusted provisioning of the active encrypted package."""

        with self._lock:
            self._identity.require_role(
                authority_token, {Role.AUTHORITY}
            )

            self._require_not_suspended()

            if centre_id not in self._offline_keys:
                raise PermissionError("Offline centre not configured")

            if self._clock() >= self._expires_at:
                raise PermissionError("Examination expired")

            active = self._active
            assignment = active["assignment"]

            if assignment is None:
                raise PermissionError("Assignment not finalized")

            paper_id = assignment.paper_for(centre_id)

            return {
                "centre_id": centre_id,
                "revision": active["revision"],
                "context": active["context"],
                "package": active["packages"][paper_id]
            }

    def issue_offline_token(
        self, authority_token, centre_id
    ):
        """Issue an offline token only for the active revision."""

        with self._lock:
            provisioned = self.get_offline_package(
                authority_token,
                centre_id
            )

            now = self._clock()

            if not self._release_at <= now < self._expires_at:
                raise PermissionError(
                    "Outside examination release window"
                )

            active = self._active

            return BlackoutMode.issue_token(
                identity=self._identity,
                authority_token=authority_token,
                centre_id=centre_id,
                package=provisioned["package"],
                context=active["context"],
                assignment=active["assignment"],
                release_engine=active["engine"],
                wrapped_keys=active["wrapped_keys"],
                centre_keys=self._offline_keys,
                signing_key=self._offline_signing_key,
                expires_at=self._expires_at
            )

    def submit_share(
        self,
        token,
        revision,
        share,
        approval_signature,
        share_signature
    ):
        with self._lock:
            self._require_not_suspended()

            active = self._active

            if revision != active["revision"]:
                raise PermissionError(
                    "Obsolete release revision"
                )

            return active["engine"].submit_share(
                token,
                share,
                approval_signature,
                share_signature
            )

    def get_status(self):
        with self._lock:
            active = self._active

            security = active["engine"].get_status()

            now = self._clock()

            if now.utcoffset() is None:
                raise ValueError("Invalid clock timezone")

            assignment_complete = (
                active["assignment"] is not None
                and active["manager"] is not None
            )

            release_window_open = (
                self._release_at <= now < self._expires_at
            )

            security["cryptographic_policy_satisfied"] = (
                security["policy_satisfied"]
            )

            security["release_window_open"] = release_window_open
            security["examination_expired"] = now >= self._expires_at

            security["policy_satisfied"] = (
                security["cryptographic_policy_satisfied"]
                and assignment_complete
                and release_window_open
                and not self._suspended
            )

            if self._suspended:
                security["status"] = "SUSPENDED"

            elif now >= self._expires_at:
                security["status"] = "EXPIRED"

            elif not assignment_complete:
                security["status"] = "AWAITING_ASSIGNMENT"

            elif not security["policy_satisfied"]:
                security["status"] = "LOCKED"

            else:
                security["status"] = "READY_FOR_VERIFICATION"

            return {
                **security,
                "suspended": self._suspended,
                "blocked_question_count":
                    len(self._blocked_question_ids),
                "active_revision": active["revision"],
                "assignment_status": (
                    "ASSIGNED"
                    if active["assignment"] is not None
                    else "PENDING"
                ),
                "paper_count": len(active["packages"])
            }
