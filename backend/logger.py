"""
Logging configuration and utilities for Claude IT Help Desk Agent
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from config import LOG_DIR, LOG_FILE

def setup_logger():
    """Setup logging configuration"""
    # Create logs directory if it doesn't exist
    os.makedirs(LOG_DIR, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Console handler (warnings and above)
    ch = logging.StreamHandler()
    ch.setLevel(logging.WARNING)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)-5s %(name)s: %(message)s"))
    
    # File handler (all levels)
    fh = RotatingFileHandler(LOG_FILE, mode="a", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)-5s %(name)s [%(filename)s:%(lineno)d]: %(message)s"))
    
    # Add handlers
    root_logger.addHandler(ch)
    root_logger.addHandler(fh)
    
    return root_logger

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)

logger = setup_logger()
