import os
import logging
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv

load_dotenv()

LOGS_DIR = os.getenv("LOGS_DIR", "backend/logs")
os.makedirs(LOGS_DIR, exist_ok=True)

def setup_logger():
    """
    Initializes root logging config. Sets console stream and rotating file output.
    """
    log_file = os.path.join(LOGS_DIR, "app.log")
    
    # Define custom formatting
    log_format = logging.Formatter(
        "[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
        
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)
    
    # File handler (rotates at 5MB, keeps 3 backups)
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(log_format)
    root_logger.addHandler(file_handler)

def get_logger(name: str = "invoice_processor"):
    """
    Get a logger instance for a specific module.
    """
    return logging.getLogger(name)

# Trigger initialization on import
setup_logger()
