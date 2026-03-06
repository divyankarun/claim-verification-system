import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime

# Ensure logs directory exists
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "claims.log")


class ClaimFlowFormatter(logging.Formatter):
    """
    Clean structured formatter that shows the pipeline flow clearly.
    Format: [TIMESTAMP] [LEVEL] [NODE/SERVICE] → message
    """
    LEVEL_ICONS = {
        "INFO": "✅",
        "WARNING": "⚠️",
        "ERROR": "❌",
        "DEBUG": "🔍",
    }

    def format(self, record):
        icon = self.LEVEL_ICONS.get(record.levelname, "ℹ️")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        source = f"{record.module}.{record.funcName}"
        
        line = f"[{timestamp}] {icon} [{record.levelname}] [{source}] → {record.getMessage()}"
        
        # Append extra structured data if present
        if hasattr(record, "extra_data") and record.extra_data:
            for k, v in record.extra_data.items():
                line += f"\n     └─ {k}: {v}"

        return line


def setup_logger(name="claim_bot"):
    """
    File-only logger with clean structured output.
    All logs go to logs/claims.log — no terminal output.
    """
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=5*1024*1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(ClaimFlowFormatter())

    logger.addHandler(file_handler)
    logger.propagate = False

    return logger


# Singleton
logger = setup_logger()
