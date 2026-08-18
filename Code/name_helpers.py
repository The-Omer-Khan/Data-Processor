import os
import threading
import pandas as pd
from faker import Faker
from queue import Queue
from datetime import datetime
from tkinter import messagebox


emptySummary = {
        "files_created": 0,
        "rows_processed": 0,
        "total_time": 0.0
    }

def fake_names(csv_file_path, output_file_path, log_queue, source):
    start_time = datetime.now()
    data = pd.read_csv(csv_file_path)
    fake = Faker()
    
    timestamp = start_time.strftime("%m%d%y")
    
    summary = emptySummary
    
    row_count = data.shape[0]
    first_names = [fake.first_name() for _ in range(row_count)]
    last_names = [fake.last_name() for _ in range(row_count)]

    data['First Name'] = first_names
    data['Last Name'] = last_names

    elapsed_time = start_time-datetime.now()
    summary["rows_processed"] += row_count
    summary["total_time"] += elapsed_time.total_seconds()

    file_path = f"{output_file_path}_{source}_{timestamp}.csv"
    print(file_path)
    data.to_csv(file_path, index=False)

    return summary

def process_names(input_files, output_folder, log_folder, log_widget, progress_var, root, source):
    log_queue \
        = Queue()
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
                # progress_bar['value'] = (current / total) * 100

            except:
                continue

    log_thread = threading.Thread(target=log_writer, daemon=True)
    progress_thread = threading.Thread(target=progress_updater, daemon=True)

    log_thread.start()
    progress_thread.start()

    # Convert input_files from string to list before passing it
    processing_thread = threading.Thread(target=run, args=(
    input_files.get().split("|||"), output_folder.get(), log_folder.get(), log_queue, progress_queue, source), daemon=True)
    processing_thread.start()

    def on_processing_done():
        processing_thread.join()
        log_queue.put("DONE")
        progress_queue.put("DONE")
        log_thread.join()
        progress_thread.join()
        # Show processing complete message centered on the main window
        center_message(root, "Processing Complete", "Processing of files is complete.")

    threading.Thread(target=on_processing_done, daemon=True).start()

def center_message(root, title, message):
    messagebox.showinfo(title, message)

def run(input_files, output_folder, log_folder, log_queue, progress_queue, source):
    file_suffixes = {
        os.path.join(output_folder, "deduplicated"): {'file_count': 1, 'rows_written': 0},
    }
    summary = emptySummary

    total_files = len(input_files)
    for i, file in enumerate(input_files):
        summary = fake_names(file, output_folder, log_queue, source)
        summary["files_created"] += sum(file_suffixes[key]['file_count'] for key in file_suffixes)
        summary["rows_processed"] += summary["rows_processed"]
        # Update progress
        progress_queue.put((i + 1, total_files))

    # Correct total files created
    summary["files_created"] = sum(file_suffixes[key]['file_count'] for key in file_suffixes)

    # Output summary
    summary_log = (
        f"Files created: {summary['files_created']}\n"
        f"Rows processed: {summary['rows_processed']}\n"
        f"Total time: {summary['total_time']:.2f} seconds\n"
    )

    log_queue.put(summary_log)

    log_filename = f"log_-deduplicator_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_filepath = os.path.join(log_folder, log_filename)

    with open(log_filepath, 'w') as log_file:
        log_file.write(summary_log)
