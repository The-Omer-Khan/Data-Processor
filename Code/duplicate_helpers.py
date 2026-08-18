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


# Set up logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

number_columns = {
    "phone", "number", "cellphone", "cell_phone",
}

mail_columns = {
    "username", "email", "mail", "",
}


def normalize_remove_duplicate_numbers(df, phone_column, seen_numbers):
    
    df['original_phone_number'] = df[phone_column].astype(str)  # Keep original phone number for debugging
    df[phone_column] = df[phone_column].astype(str).str.replace(r'\D', '', regex=True)  # Remove non-numeric characters

    df = df[~df[phone_column].isin(seen_numbers)]

    seen_numbers.update(df[phone_column])

    return df.drop(columns=['original_phone_number'])



def remove_duplicate_emails(df, emails_column, seen_columns):
    df['original_email'] = df[emails_column].astype(str)  # Keep original email for debugging

    df[emails_column] = df[emails_column].str.lower().str.strip()

    df = df.drop_duplicates(subset=[emails_column])

    df = df[~df[emails_column].isin(seen_columns)]

    seen_columns.update(df[emails_column])

    return df.drop(columns=['original_email'])



def save_chunk(df, file_path_base, source, max_rows, file_suffixes, date_str):
    chunk_size = df.shape[0]
    if chunk_size > max_rows:
        raise ValueError(f"Chunk size exceeds the max rows {max_rows}")

    
    rows_written = file_suffixes[file_path_base]['rows_written']
    file_count = file_suffixes[file_path_base]['file_count']

    if rows_written + chunk_size > max_rows:
        file_count += 1
        rows_written = 0

    file_path = f"{file_path_base}_{source}_{date_str}_part{file_count}.csv"

    df.to_csv(file_path, index=False, mode='a' if rows_written else 'w', header=not rows_written)

    rows_written += chunk_size
    file_suffixes[file_path_base]['rows_written'] = rows_written
    file_suffixes[file_path_base]['file_count'] = file_count

    return file_count



def process_file(file_path, output_folder, max_rows, file_suffixes, source, date_str, seen_columns,
                 log_queue, email=True):

    column = "Email"
    if not email:
        column = "Phone_Numbers"

    chunksize = MaxRowsPerFile

    summary = {
        "total_items_processed": 0,
        "total_items_deleted": 0
    }

    start_time = time.time()


    try:
        for chunk in pd.read_csv(file_path, chunksize=chunksize, low_memory=False):
            data_column = None
            for col in chunk.columns:
                # by default the function processes for mail_columns
                if email:
                    if col.strip().lower() in mail_columns:
                        data_column = col
                        break
                else:
                    if col.strip().lower() in number_columns:
                        data_column = col
                        break

            if data_column is None:
                raise KeyError(f"No column named {column} found in the file.")

            summary["total_items_processed"] += len(chunk)

            before_dedup = len(chunk)

            if email:
                chunk = remove_duplicate_emails(chunk, data_column, seen_columns)
            else:
                chunk = normalize_remove_duplicate_numbers(chunk, data_column, seen_columns)

            after_dedup = len(chunk)
            summary["total_items_deleted"] += (before_dedup - after_dedup)

            file_count = save_chunk(chunk, os.path.join(output_folder, "deduplicated"), source,
                                    max_rows,
                                    file_suffixes, date_str)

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

    return summary, elapsed_time


def run_processing(input_files, output_directory, log_directory, source, log_queue, progress_queue, email=True):
    max_rows_per_file = MaxRowsPerFile
    file_suffixes = {
        os.path.join(output_directory, "deduplicated"): {'file_count': 1, 'rows_written': 0},
    }
    seen_columns = set()

    overall_summary = {
        "total_files_created": 0,
        "total_items_processed": 0,
        "total_items_deleted": 0,
        "total_processing_time": 0.0
    }

    total_files = len(input_files)
    for i, file in enumerate(input_files):
        if email:
            summary, elapsed_time = process_file(file, output_directory, max_rows_per_file, file_suffixes, source,
                                                 datetime.today().strftime('%m-%d-%y'), seen_columns, log_queue, True)

        else:
            summary, elapsed_time = process_file(file, output_directory, max_rows_per_file, file_suffixes, source,
                                                 datetime.today().strftime('%m-%d-%y'), seen_columns, log_queue, False)

        overall_summary["total_files_created"] += sum(file_suffixes[key]['file_count'] for key in file_suffixes)
        overall_summary["total_items_processed"] += summary["total_items_processed"]
        overall_summary["total_items_deleted"] += summary["total_items_deleted"]
        overall_summary["total_processing_time"] += elapsed_time

        progress_queue.put((i + 1, total_files))


    overall_summary["total_files_created"] = sum(file_suffixes[key]['file_count'] for key in file_suffixes)


    summary_log = (
        f"Number of total files created: {overall_summary['total_files_created']}\n"
        f"Number of total items processed: {overall_summary['total_items_processed']}\n"
        f"Number of total items deleted due to duplication: {overall_summary['total_items_deleted']}\n"
        f"Total processing time: {overall_summary['total_processing_time']:.2f} seconds\n"
    )

    log_queue.put(summary_log)

    # Save summary to log file
    log_filename = f"log_-deduplicator_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_filepath = os.path.join(log_directory, log_filename)

    with open(log_filepath, 'w') as log_file:
        log_file.write(summary_log)


def start_processing(input_files, output_directory, log_directory, source, log_widget, progress_var, root, progress_bar ,email=True):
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

    processing_thread = threading.Thread(target=run_processing, args=(
    input_files.get().split("|||"), output_directory.get(), log_directory.get(), source, log_queue, progress_queue, email),
                                         daemon=True)
    processing_thread.start()

    def on_processing_done():
        processing_thread.join()
        log_thread.join()
        progress_thread.join()
        center_messagebox(root,"Complete", "No files remain")

    threading.Thread(target=on_processing_done, daemon=True).start()


def center_messagebox(root, title, message):
    messagebox.showinfo(title, message)
