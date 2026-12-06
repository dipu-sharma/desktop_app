import PyInstaller.__main__
import os
import platform
import sys

# Identify current OS
is_windows = platform.system() == "Windows"

# Define entry point
entry_point = 'main.py'

# Define data files (ONLY assets like icons, images, etc.)
# Format: ('source_path', 'destination_folder')
# Note: On Windows, PyInstaller uses ';' as separator, on Linux ':'
sep = ';' if is_windows else ':'

data_files = [
    (f'icons/*{sep}icons'),
    (f'bg1.jpg{sep}.'),
]

# Check for config.ini
if os.path.exists('config.ini'):
    data_files.append(f'config.ini{sep}.')

# Build the command arguments
args = [
    entry_point,
    '--name=DS_APP',
    '--onefile',            # Bundle into a single executable
    '--windowed',           # No console window for GUI applications
    '--clean',              # Clean PyInstaller cache
    '--collect-all=customtkinter',
    '--collect-all=CTkMessagebox',
    '--collect-all=tkcalendar',
    '--hidden-import=babel.numbers', # Common hidden import for tkcalendar/babel
    '--hidden-import=sqlcipher3',
]

# Add data files to command
for df in data_files:
    args.append(f'--add-data={df}')

# Add entire folders that are NOT python packages (if any)
# If 'app' and 'models' are python packages (have __init__.py), 
# PyInstaller will find them automatically via imports.
# If they are just folders of scripts, we might need to add them.
# But since they are imported, PyInstaller is usually smart enough.

# Execute PyInstaller
print(f"Building DS_APP for {platform.system()}...")
print(f"Arguments: {' '.join(args)}")

try:
    PyInstaller.__main__.run(args)
    print("\nBuild completed successfully!")
    print("The executable can be found in the 'dist' folder.")
except Exception as e:
    print(f"\nBuild failed: {e}")
