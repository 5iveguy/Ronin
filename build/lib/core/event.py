from datetime import datetime


class RoninEvent:
    def __init__(self, source_url=None):
        self.id = None
        self.timestamp = datetime.utcnow().isoformat()
        self.source_url = source_url

        # Acquisition
        self.file_path = None
        self.file_size = None

        # Verification
        self.exists = None
        self.computed_hash = None
        self.expected_hash = None
        self.hash_match = None

        # Intelligence
        self.trust_score = None
        self.trust_level = None
        self.risk_flags = []

        # Security
        self.security_action = None
        self.security_reason = None

    def to_dict(self):
        return self.__dict__
