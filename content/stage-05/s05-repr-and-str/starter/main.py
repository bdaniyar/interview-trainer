class Job:
    def __init__(self, job_id):
        self.job_id = job_id

    def __repr__(self):
        return f"Job(job_id={self.job_id!r})"

    def __str__(self):
        return f"Задача {self.job_id}"

job = Job(7)
print(job)
print([job])
