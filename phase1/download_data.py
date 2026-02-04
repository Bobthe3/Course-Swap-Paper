"""
Phase 1 - Step 1: Download schedule and enrollment data from
UCSD-Historical-Enrollment-Data GitHub repos.

Downloads:
  - Schedule TSVs (contain section meeting times)
  - Section-level enrollment CSVs (contain enrollment over time)
  - Raw enrollment CSVs (contain per-snapshot enrollment counts)

We focus on FA24 as our primary term for analysis.
"""

import os
import sys
import requests
import csv
import io
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "https://raw.githubusercontent.com/UCSD-Historical-Enrollment-Data"
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
TERMS = ["FA24", "WI24", "SP24", "WI25"]  # Multiple terms for cross-term validation


def download_file(url, dest, quiet=False):
    """Download a file if it doesn't already exist."""
    if os.path.exists(dest):
        if not quiet:
            print(f"  [skip] {os.path.basename(dest)}")
        return True
    if not quiet:
        print(f"  [get]  {os.path.basename(dest)}")
    try:
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            if not quiet:
                print(f"  [FAIL] HTTP {r.status_code} for {url}")
            return False
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(r.content)
        return True
    except Exception as e:
        if not quiet:
            print(f"  [FAIL] {e} for {url}")
        return False


def download_files_parallel(tasks, max_workers=10, desc="Downloading"):
    """Download multiple files in parallel. Tasks is list of (url, dest) tuples."""
    success = 0
    failed = 0
    skipped = 0
    total = len(tasks)
    
    # Filter out already existing files
    to_download = []
    for url, dest in tasks:
        if os.path.exists(dest):
            skipped += 1
        else:
            to_download.append((url, dest))
    
    if skipped > 0:
        print(f"  {desc}: {skipped} already exist, {len(to_download)} to download")
    
    if not to_download:
        return skipped, 0
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(download_file, url, dest, quiet=True): (url, dest) 
                   for url, dest in to_download}
        done = 0
        for future in as_completed(futures):
            done += 1
            if future.result():
                success += 1
            else:
                failed += 1
            # Progress indicator every 100 files
            if done % 100 == 0 or done == len(to_download):
                print(f"  {desc}: {done}/{len(to_download)} ({success} ok, {failed} failed)")
    
    return skipped + success, failed


def download_schedules():
    """Download schedule TSVs from the main UCSDHistEnrollData repo."""
    print("=== Downloading schedule TSVs ===")
    for term in TERMS:
        url = f"{BASE}/UCSDHistEnrollData/master/data/schedules/{term}.tsv"
        dest = os.path.join(DATA_DIR, f"schedule_{term}.tsv")
        download_file(url, dest)


def list_section_csvs(term_repo):
    """List section CSV files from a term repo via Git Trees API (handles >1000 files)."""
    # Use Git Trees API which returns all files, unlike contents API which truncates at 1000
    api_url = f"https://api.github.com/repos/UCSD-Historical-Enrollment-Data/{term_repo}/git/trees/main?recursive=1"
    r = requests.get(api_url, timeout=60)
    if r.status_code != 200:
        print(f"  [FAIL] Cannot get tree for {term_repo}: HTTP {r.status_code}")
        return []
    data = r.json()
    if "tree" not in data:
        print(f"  [FAIL] No tree in response for {term_repo}")
        return []
    # Extract section CSV filenames
    section_files = [
        f["path"].replace("section/", "")
        for f in data["tree"]
        if f["path"].startswith("section/") and f["path"].endswith(".csv")
    ]
    return section_files


def download_section_csvs():
    """Download section-level enrollment CSVs using parallel downloads."""
    print("=== Downloading section enrollment CSVs ===")
    for term in TERMS:
        term_repo = "20" + term[2:4] + {"FA": "Fall", "WI": "Winter", "SP": "Spring"}[term[:2]]
        section_dir = os.path.join(DATA_DIR, f"sections_{term}")
        os.makedirs(section_dir, exist_ok=True)

        csvs = list_section_csvs(term_repo)
        print(f"  Found {len(csvs)} section files for {term}")
        
        # Build task list
        tasks = []
        for fname in csvs:
            url = f"{BASE}/{term_repo}/master/section/{fname}"
            dest = os.path.join(section_dir, fname)
            tasks.append((url, dest))
        
        # Download in parallel
        success, failed = download_files_parallel(tasks, max_workers=20, desc=f"{term} sections")
        print(f"  Completed: {success} successful, {failed} failed")


def download_raw_snapshots():
    """Skip raw snapshots - section CSVs already contain full time series."""
    print("=== Skipping raw snapshots (not needed - section CSVs have time series) ===")


if __name__ == "__main__":
    download_schedules()
    download_section_csvs()
    download_raw_snapshots()
    print("\nDone. Data saved to:", DATA_DIR)
