import os
import tarfile
import lz4.frame
import shutil
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

CHECKPOINT_FILE = "compression_checkpoint.txt"

def compress_folder(input_path, output_path):
    """Compress a folder using tar and LZ4."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    tar_path = output_path.replace('.lz4', '.tar')
    
    # Create a tar archive of the folder
    with tarfile.open(tar_path, "w") as tar:
        tar.add(input_path, arcname=os.path.basename(input_path))
    
    # Compress the tar archive using LZ4 with compression level 11
    with open(tar_path, 'rb') as f_in:
        with lz4.frame.open(output_path, 'wb', compression_level=11) as f_out:
            shutil.copyfileobj(f_in, f_out)
    
    # Remove the .tar file after compression
    os.remove(tar_path)

def select_folder(prompt):
    """Open a dialog to select a folder and return its path."""
    root = tk.Tk()
    root.withdraw()  # Hide the root window
    folder_selected = filedialog.askdirectory(title=prompt)
    root.destroy()
    return folder_selected

def format_time(seconds):
    """Convert time in seconds to hh:mm:ss format."""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{int(hours):02}:{int(minutes):02}:{int(seconds):02}"

def load_checkpoint():
    """Load the checkpoint file to get the list of completed folders."""
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, 'r') as f:
            completed_folders = f.read().splitlines()
    else:
        completed_folders = []
    return set(completed_folders)

def update_checkpoint(folder):
    """Update the checkpoint file with a newly completed folder."""
    with open(CHECKPOINT_FILE, 'a') as f:
        f.write(folder + '\n')

def show_progress(progress_var, progress, percentage_label):
    """Update the progress bar and percentage label."""
    progress_var.set(progress)
    percentage_label.config(text=f"{int(progress)}%")
    progress_var.get()  # Ensure the progress value is refreshed

def perform_compression(progress_window, progress_var, percentage_label, input_folder, output_folder):
    """Perform compression tasks."""
    output_folder_structure = os.path.join(output_folder, os.path.basename(input_folder))
    shutil.copytree(input_folder, output_folder_structure)

    start_time = time.time()  # Start time

    completed_folders = load_checkpoint()  # Load the list of completed folders

    # Count total number of folders to be compressed
    total_folders = 0
    for root, dirs, _ in os.walk(output_folder_structure, topdown=False):
        for d in dirs:
            folder_path = os.path.join(root, d)
            if not any(os.path.isdir(os.path.join(folder_path, sub_d)) for sub_d in os.listdir(folder_path)):
                total_folders += 1
    for root, dirs, _ in os.walk(output_folder_structure, topdown=False):
        for d in dirs:
            folder_path = os.path.join(root, d)
            if any(f.endswith('.tar.lz4') for f in os.listdir(folder_path)):
                total_folders += 1
    total_folders += 1  # For the final parent folder

    processed_folders = 0

    # First pass: Compress innermost folders (folders without subfolders)
    for root, dirs, _ in os.walk(output_folder_structure, topdown=False):
        for d in dirs:
            folder_path = os.path.join(root, d)
            archive_path = os.path.join(root, f"{d}.tar.lz4")
            if folder_path in completed_folders:
                continue
            if not any(os.path.isdir(os.path.join(folder_path, sub_d)) for sub_d in os.listdir(folder_path)):
                compress_folder(folder_path, archive_path)
                shutil.rmtree(folder_path)
                update_checkpoint(folder_path)  # Mark this folder as completed
                processed_folders += 1
                show_progress(progress_var, (processed_folders / total_folders) * 100, percentage_label)
                progress_window.update_idletasks()  # Update the UI

    # Second pass: Compress remaining subfolders (now containing .tar.lz4 files)
    for root, dirs, _ in os.walk(output_folder_structure, topdown=False):
        for d in dirs:
            folder_path = os.path.join(root, d)
            archive_path = os.path.join(root, f"{d}.tar.lz4")
            if folder_path in completed_folders:
                continue
            if any(f.endswith('.tar.lz4') for f in os.listdir(folder_path)):
                compress_folder(folder_path, archive_path)
                shutil.rmtree(folder_path)
                update_checkpoint(folder_path)  # Mark this folder as completed
                processed_folders += 1
                show_progress(progress_var, (processed_folders / total_folders) * 100, percentage_label)
                progress_window.update_idletasks()  # Update the UI

    parent_folder_archive_path = os.path.join(output_folder, f"{os.path.basename(input_folder)}.tar.lz4")
    if output_folder_structure not in completed_folders:
        compress_folder(output_folder_structure, parent_folder_archive_path)
        shutil.rmtree(output_folder_structure)
        update_checkpoint(output_folder_structure)  # Mark the parent folder as completed
        processed_folders += 1
        show_progress(progress_var, (processed_folders / total_folders) * 100, percentage_label)
        progress_window.update_idletasks()  # Update the UI

    end_time = time.time()  # End time
    total_time_seconds = end_time - start_time  # Calculate total time taken
    total_time_formatted = format_time(total_time_seconds)  # Convert time to hh:mm:ss format
    
    messagebox.showinfo("Done", f"Compression complete!\nTotal time taken: {total_time_formatted}")
    
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)

    progress_window.destroy()

def main():
    """Main function to start the compression process with progress display."""
    input_folder = select_folder("Select the input folder")
    output_folder = select_folder("Select the output folder")

    # Create a new Tkinter window for progress display
    progress_window = tk.Tk()
    progress_window.title("Compression Progress")

    # Create a style for the progress bar
    style = ttk.Style(progress_window)
    style.theme_use('clam')  # Use the 'clam' theme, which is modern and clean
    style.configure("TProgressbar", thickness=20)  # Adjust thickness for better visibility
    
    progress_var = tk.DoubleVar()
    
    # Create a ttk Progressbar widget
    progress_bar = ttk.Progressbar(progress_window, length=400, variable=progress_var, maximum=100, style="TProgressbar")
    progress_bar.pack(pady=20, padx=20, fill=tk.X)

    # Create a label to display the percentage completed
    percentage_label = tk.Label(progress_window, text="0%", font=("Arial", 16))
    percentage_label.pack(pady=10)

    # Perform the compression process
    perform_compression(progress_window, progress_var, percentage_label, input_folder, output_folder)

    progress_window.mainloop()

if __name__ == "__main__":
    main()
