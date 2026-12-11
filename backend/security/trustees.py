
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey
)
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature


class CerberusLock:

    REQUIRED_APPROVALS = 3
    TOTAL_TRUSTEES = 5

    def __init__(self, public_keys, release_context):

        expected_ids = {
            "TR01", "TR02", "TR03", "TR04", "TR05"
        }

        if set(public_keys) != expected_ids:
            raise ValueError(
                "Exactly five registered trustees required"
            )

        if not isinstance(release_context, bytes) or not release_context:
            raise ValueError("Valid release context required")

        registered_keys = [
            key.public_bytes(
                serialization.Encoding.Raw,
                serialization.PublicFormat.Raw
            )
            for key in public_keys.values()
        ]

        if len(set(registered_keys)) != 5:
            raise ValueError(
                "Trustees must have distinct signing keys"
            )

        self._public_keys = dict(public_keys)
        self._approvals = {}

        self._message = (
            b"GHOST-PAPER|RELEASE-APPROVAL|"
            + release_context
        )

    @property
    def approval_message(self):
        return self._message

    def approve(self, trustee_id, signature):

        if trustee_id not in self._public_keys:
            raise PermissionError("Unknown trustee")

        public_key = self._public_keys[trustee_id]

        try:
            public_key.verify(
                signature,
                self._message
            )

        except InvalidSignature:
            raise PermissionError(
                "Invalid trustee signature"
            ) from None

        if trustee_id in self._approvals:
            raise ValueError(
                "Trustee has already approved"
            )

        self._approvals[trustee_id] = signature

        return self.get_status()

    def is_authorized(self):

        return (
            len(self._approvals)
            >= self.REQUIRED_APPROVALS
        )

    def get_status(self):

        return {
            "total_trustees": self.TOTAL_TRUSTEES,
            "required_approvals": self.REQUIRED_APPROVALS,
            "approval_count": len(self._approvals),
            "approved_trustees": sorted(self._approvals),
            "authorized": self.is_authorized()
        }


# Local demonstration using synthetic trustees

if __name__ == "__main__":

    private_keys = {
        f"TR{i:02d}": Ed25519PrivateKey.generate()
        for i in range(1, 6)
    }

    public_keys = {
        trustee_id: key.public_key()
        for trustee_id, key in private_keys.items()
    }

    cerberus = CerberusLock(
        public_keys,
        b"MOCK-EXAM-001|version:1"
    )

    print("CERBERUS LOCK INITIALIZED")
    print("-------------------------")
    print("Total trustees: 5")
    print("Required approvals: 3")

    print("\nInitial authorization:",
          cerberus.is_authorized())

    for trustee_id in ["TR01", "TR02", "TR03"]:

        signature = private_keys[trustee_id].sign(
            cerberus.approval_message
        )

        status = cerberus.approve(
            trustee_id,
            signature
        )

        print("\nTrustee:", trustee_id)
        print("Approval received")
        print("Total approvals:",
              status["approval_count"])
        print("Authorized:",
              status["authorized"])

    print("\nFinal status:")
    print(cerberus.get_status())
