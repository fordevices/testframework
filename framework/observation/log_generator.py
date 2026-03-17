import logging
import os
import pathlib

import colorlog

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s"
COLOR_FORMAT = "%(log_color)s%(asctime)s [%(levelname)-8s]%(reset)s %(name)s — %(message)s"


class LogGenerator:
    """Configures logging and manages per-run output directory (Layer 5)."""

    def __init__(self, run_id: str, base_dir: str = "executions"):
        self.run_id = run_id
        self.run_dir = pathlib.Path(base_dir) / f"RUN_{run_id}"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._setup_logging()
        logger.info("LogGenerator ready: run_dir=%s", self.run_dir)

    def _setup_logging(self):
        root = logging.getLogger()
        if root.handlers:
            return  # already configured
        root.setLevel(logging.DEBUG)

        # Console handler with colour
        ch = colorlog.StreamHandler()
        ch.setFormatter(colorlog.ColoredFormatter(COLOR_FORMAT))
        ch.setLevel(logging.DEBUG)
        root.addHandler(ch)

        # File handler — plain text
        log_file = self.run_dir / "run.log"
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(logging.Formatter(LOG_FORMAT))
        fh.setLevel(logging.DEBUG)
        root.addHandler(fh)

    @property
    def log_file(self) -> pathlib.Path:
        return self.run_dir / "run.log"
