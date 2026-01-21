import logging
import os
from datetime import datetime

def setup_logger(name, log_dir=".tmp/logs"):
    """
    Sets up a standard logger that writes to both console and file.
    
    Args:
        name (str): Name of the logger (usually __name__)
        log_dir (str): Directory to save log files
        
    Returns:
        logging.Logger: Configured logger instance
    """
    # Ensure log directory exists
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        
    # Create filename based on date
    timestamp = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(log_dir, f"{timestamp}.log")
    
    # Configure logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Check if handlers already exist to avoid duplicate logs
    if not logger.handlers:
        # File Handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Console Handler
        console_handler = logging.StreamHandler()
        # On Windows, stdout might not accept utf-8 bytes directly if not configured,
        # but let's try to keep it simple. If this fails, we strip emojis in the usage code.
        console_formatter = logging.Formatter(
            '%(levelname)s: %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
    return logger
