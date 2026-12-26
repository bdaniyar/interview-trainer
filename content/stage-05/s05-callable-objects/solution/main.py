class UploadBudget:
    def __init__(self, limit):
        if limit < 0:
            raise ValueError("negative limit")
        self.remaining = limit

    def __call__(self, size):
        if size < 0:
            raise ValueError("negative size")
        if size > self.remaining:
            return False
        self.remaining -= size
        return True
