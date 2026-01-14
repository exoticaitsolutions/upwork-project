"""
Excel input/output operations for keywords and job results.
"""
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
from zipfile import BadZipFile

import pandas as pd

from config.settings import KEYWORDS_FILE, OUTPUT_FILE

logger = logging.getLogger(__name__)


def read_keywords(file_path: Path = None) -> List[str]:
    """
    Read keywords from Excel file.
    
    Args:
        file_path: Path to keywords Excel file. Defaults to KEYWORDS_FILE.
    
    Returns:
        List of keyword strings from the first column.
    """
    if file_path is None:
        file_path = KEYWORDS_FILE
    
    try:
        if not file_path.exists():
            logger.error(f"Keywords file not found: {file_path}")
            raise FileNotFoundError(
                f"Keywords file not found: {file_path}\n"
                f"Please create {file_path} with keywords in the first column."
            )
        
        df = pd.read_excel(file_path, engine="openpyxl")
        
        # Get first column and remove empty values
        keywords = df.iloc[:, 0].dropna().astype(str).str.strip().tolist()
        keywords = [k for k in keywords if k]  # Remove empty strings
        
        logger.info(f"Read {len(keywords)} keywords from {file_path}")
        return keywords
    
    except BadZipFile as e:
        error_msg = (
            f"The keywords file appears to be corrupted or not a valid Excel file: {file_path}\n"
            f"Please ensure the file is a valid .xlsx file. You can recreate it with sample keywords."
        )
        logger.error(error_msg)
        raise ValueError(error_msg) from e
    
    except Exception as e:
        error_msg = f"Error reading keywords from {file_path}: {e}"
        logger.error(error_msg)
        raise


def write_jobs_to_excel(jobs: List[Dict[str, Any]], file_path: Path = None, append: bool = True):
    """
    Write job data to Excel file.
    
    Args:
        jobs: List of job dictionaries
        file_path: Path to output Excel file. Defaults to OUTPUT_FILE.
        append: If True, append to existing file. If False, overwrite.
    """
    if file_path is None:
        file_path = OUTPUT_FILE
    
    try:
        # Create DataFrame from jobs
        df_new = pd.DataFrame(jobs)
        
        if df_new.empty:
            logger.warning("No jobs to write to Excel")
            return
        
        # Ensure output directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        if append and file_path.exists():
            # Read existing data
            df_existing = pd.read_excel(file_path, engine="openpyxl")
            # Combine with new data
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            # Remove duplicates based on job URL
            df_combined = df_combined.drop_duplicates(subset=["Job URL"], keep="first")
            df_final = df_combined
            logger.info(f"Appended {len(df_new)} jobs to existing file (total: {len(df_final)} unique jobs)")
        else:
            df_final = df_new
            logger.info(f"Writing {len(df_final)} jobs to new file")
        
        # Write to Excel with formatting
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            df_final.to_excel(writer, index=False, sheet_name="Upwork Jobs")
            
            # Get the worksheet for formatting
            worksheet = writer.sheets["Upwork Jobs"]
            
            # Auto-adjust column widths
            for idx, col in enumerate(df_final.columns, 1):
                max_length = max(
                    df_final[col].astype(str).map(len).max(),
                    len(str(col))
                )
                worksheet.column_dimensions[chr(64 + idx)].width = min(max_length + 2, 50)
        
        logger.info(f"Successfully wrote jobs to {file_path}")
    
    except Exception as e:
        logger.error(f"Error writing jobs to Excel: {e}")
        raise


def get_excel_columns() -> List[str]:
    """
    Get the standard column names for job data.
    
    Returns:
        List of column names in order.
    """
    return [
        "Search Keyword",
        "Job Title",
        "Job URL",
        "Hourly Rate",
        "Posted Time",
        "Job Description",
        "Job Type",
        "Extraction Timestamp",
    ]
