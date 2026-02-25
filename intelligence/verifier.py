import hashlib
import os


class VerificationResult:
    def __init__(self, file_path, exists, computed_hash=None, expected_hash=None):
        self.file_path = file_path
        self.exists = exists
        self.computed_hash = computed_hash
        self.expected_hash = expected_hash
        self.hash_match = (
            computed_hash == expected_hash if expected_hash else None
        )

    def to_dict(self):
        return {
            "file_path": self.file_path,
            "exists": self.exists,
            "computed_hash": self.computed_hash,
            "expected_hash": self.expected_hash,
            "hash_match": self.hash_match,
        }


def compute_sha256(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_file(file_path, expected_hash=None):
    if not os.path.exists(file_path):
        return VerificationResult(file_path, exists=False)

    computed = compute_sha256(file_path)

    return VerificationResult(
        file_path=file_path,
        exists=True,
        computed_hash=computed,
        expected_hash=expected_hash,
    )

