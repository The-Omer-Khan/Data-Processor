import re
import os
import time
import logging
import threading
import pandas as pd
from queue import Queue
from datetime import datetime
from tkinter import messagebox

# Adjust Chunk Sizes as needed, currently set to 50K rows
MaxRowsPerFile = 50000

# Types
education = ".edu"
gov = ".gov"

# Email
regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


# Expand this list as needed
valid_mail_list = set([
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",  "icloud.com", "live.com", "msn.com",
])


def classify_email(email):
    if pd.isna(email) or not regex.match(email):
        return "invalid"
    domain = email.split('@')[-1]
    if domain in valid_mail_list:
        return "personal"
    elif domain.endswith(education):
        return "educational"
    elif domain.endswith(gov):
        return "government"
    else:
        return "business"

def remove_duplicate_emails(df, email_column, seen_emails):
    df[email_column] = df[email_column].str.lower()
    df = df[~df[email_column].isin(seen_emails)]
    seen_emails.update(df[email_column].tolist())
    return df

def save_chunk(df, path, source, max_rows, file_suffixes, date_str):
    chunk_size = df.shape[0]
    if chunk_size > max_rows:
        raise ValueError(f"Chunk Exceeded Max Rows {MaxRowsPerFile}")

    # Check if the file needs to be split
    rows_written = file_suffixes[path]['rows_written']
    file_count = file_suffixes[path]['file_count']

    if rows_written + chunk_size > max_rows:
        file_count += 1
        rows_written = 0

    file_path = f"{path}_{source}_{date_str}_part{file_count}.csv"

    df.to_csv(file_path, index=False, mode='a' if rows_written else 'w', header=not rows_written)

    rows_written += chunk_size
    file_suffixes[path]['rows_written'] = rows_written
    file_suffixes[path]['file_count'] = file_count

def process_file(file_path, output_folder, max_rows, file_suffixes, source, date, seen_emails, log_queue):
    logging.info(f"Currently Processing : {file_path}")
    log_queue.put(f"Currently Processing : {file_path}")
    chunkSize = MaxRowsPerFile

    summary = {
        "emails_processed": 0,
        "emails_removed": 0,
        "email_categories": {"invalid": 0, "business": 0, "personal": 0, "educational": 0, "government": 0}
    }

    start_time = time.time()

    try :
        for chunk in pd.read_csv(file_path, chunksize=chunkSize, low_memory=False):
            email_column = None
            for col in chunk.columns:
                if col.strip().lower() == 'email':
                    email_column = col
                    break

            if email_column is None:
                raise KeyError("No column named 'Email' found in the file.")

            logging.info(f"Processing chunk with {len(chunk)} rows")
            log_queue.put(f"Processing chunk with {len(chunk)} rows")

            summary["total_emails_processed"] += len(chunk)

            # Deduplicate emails
            before_dedup = len(chunk)
            chunk = remove_duplicate_emails(chunk, email_column, seen_emails)
            after_dedup = len(chunk)
            summary["total_emails_deleted"] += (before_dedup - after_dedup)

            # Classify emails
            chunk['Email Type'] = chunk[email_column].apply(classify_email)

            # Separate rows by email type
            email_types = ['invalid', 'business', 'personal', 'educational', 'government']
            for email_type in email_types:
                chunk_type = chunk[chunk['Email Type'] == email_type]
                if not chunk_type.empty:
                    save_chunk(chunk_type, os.path.join(output_folder, email_type), source, max_rows,
                               file_suffixes, date)
                    logging.info(f"Saved {len(chunk_type)} {email_type} emails")
                    log_queue.put(f"Saved {len(chunk)} {email_type} emails")
                    summary["email_categories"][email_type] += len(chunk_type)

    except FileNotFoundError:
        logging.error(f"File not found: {file_path}")
        log_queue.put(f"File not found: {file_path}")
        return summary, 0

    except Exception as e:
        logging.error(f"Error processing file {file_path}: {str(e)}")
        log_queue.put(f"Error processing file {file_path}: {str(e)}")
        return summary, 0

    elapsed_time = time.time() - start_time
    log_queue.put(f"Elapsed time for processing {file_path}: {elapsed_time:.2f} seconds")

    return summary

def processing_start(input_files, output_folder, log_folder, source, log_queue, progress_queue):
    max_rows = MaxRowsPerFile

    file_suffixes = {
        os.path.join(output_folder, "invalid"): {'file_count': 1, 'rows_written': 0},
        os.path.join(output_folder, "business"): {'file_count': 1, 'rows_written': 0},
        os.path.join(output_folder, "personal"): {'file_count': 1, 'rows_written': 0},
        os.path.join(output_folder, "educational"): {'file_count': 1, 'rows_written': 0},
        os.path.join(output_folder, "government"): {'file_count': 1, 'rows_written': 0},
    }

    seen_emails = set()

    # Process each file and collect summaries
    overall_summary = {
        "files_made": 0,
        "total_emails_processed": 0,
        "total_emails_deleted": 0,
        "email_categories": {"invalid": 0, "business": 0, "personal": 0, "educational": 0, "government": 0}
    }

    total_files = len(input_files)
    for i, file in enumerate(input_files):
        summary = process_file(file, output_folder, max_rows, file_suffixes, source,
                               datetime.today().strftime('%m-%d-%y'), seen_emails, log_queue)
        overall_summary["files_made"] += sum(file_suffixes[key]['file_count'] for key in file_suffixes)
        overall_summary["total_emails_processed"] += summary["total_emails_processed"]
        overall_summary["total_emails_deleted"] += summary["total_emails_deleted"]
        for key in overall_summary["email_categories"]:
            overall_summary["email_categories"][key] += summary["email_categories"][key]

        # Update progress
        progress_queue.put((i+ 1, total_files))

    # Output summary
    summary_log = (
        f"Number of total files created: {overall_summary['files_made']}\n"
        f"Number of total emails processed: {overall_summary['total_emails_processed']}\n"
        f"Number of total emails deleted due to duplication: {overall_summary['total_emails_deleted']}\n"
        "Number of emails from each category saved:\n"
        f"  Invalid: {overall_summary['email_categories']['invalid']}\n"
        f"  Business: {overall_summary['email_categories']['business']}\n"
        f"  Personal: {overall_summary['email_categories']['personal']}\n"
        f"  Educational: {overall_summary['email_categories']['educational']}\n"
        f"  Government: {overall_summary['email_categories']['government']}\n"
    )

    log_queue.put(summary_log)
    # Save summary to log file
    log_filename = f"log_-deduplicator_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_filepath = os.path.join(log_folder, log_filename)

    with open(log_filepath, 'w') as log_file:
        log_file.write(summary_log)

def separator_start(input_files, output_folder, log_folder, source, log_widget, progress_var, root, progress_bar):
    log_queue = Queue()
    progress_queue = Queue()

    def log_writer():
        while True:
            try:
                message = log_queue.get(timeout=0.1)
                if message == "DONE":
                    break
                log_widget.insert('end', message + '\n')
                log_widget.see('end')
            except:
                continue

    def progress_updater():
        while True:
            try:
                progress = progress_queue.get(timeout=0.1)
                if progress == "DONE":
                    break
                current, total = progress
                progress_var.set(f"Progress: {current}/{total}")
                # progress bar needs to be set or return separately
                progress_bar['value'] = (current / total) * 100

            except:
                continue

    log_thread = threading.Thread(target=log_writer, daemon=True)
    progress_thread = threading.Thread(target=progress_updater, daemon=True)

    log_thread.start()
    progress_thread.start()

    processing_thread = threading.Thread(target=processing_start, args=(
        input_files.get().split("|||"), output_folder.get(), log_folder.get(), source, log_queue, progress_queue),
                                         daemon=True)
    processing_thread.start()

    def on_processing_done():
        processing_thread.join()
        log_queue.put("Complete")
        progress_queue.put("Complete")
        log_thread.join()
        progress_thread.join()
        # Show processing complete message centered on the main window
        center_messagebox(root,"Complete", "Emails Separated")

    threading.Thread(target=on_processing_done, daemon=True).start()

def center_messagebox(root, title, message):
    messagebox.showinfo(title, message)