from pathlib import Path


class ResumeStore:
    def __init__(self, master_resume_path: Path) -> None:
        self.master_resume_path = master_resume_path

    def load_master_resume(self) -> str:
        if not self.master_resume_path.exists():
            raise FileNotFoundError(
                f"Master resume not found at {self.master_resume_path}. "
                "Create it or set MASTER_RESUME_PATH."
            )
        resume = self.master_resume_path.read_text(encoding="utf-8").strip()
        if not resume:
            raise ValueError(f"Master resume at {self.master_resume_path} is empty.")
        return resume
