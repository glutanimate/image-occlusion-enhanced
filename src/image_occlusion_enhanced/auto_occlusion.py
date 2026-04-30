"""
OCR Engine Module
Handles all OCR processing by calling an external Python process to run Florence-2.
This prevents Anki's internal Python environment from crashing due to PyTorch DLL conflicts.
"""

from aqt import mw
import subprocess
import os
import json

def perform_ocr(image_path):
    """
    Perform OCR on an image by calling the external EasyOCR worker.
    """
    try:
        # Get path to the worker script
        worker_script = os.path.join(os.path.dirname(__file__), "easyocr_worker.py")
        
        # We need to find the system Python that has PIL and torch.
        # Anki puts its own embedded Python at the front of the PATH, which breaks 'python'.
        # We create a clean environment for the subprocess by removing Anki's paths.
        clean_env = os.environ.copy()
        if 'PATH' in clean_env:
            paths = clean_env['PATH'].split(os.pathsep)
            # Remove any path containing 'Anki'
            clean_paths = [p for p in paths if 'Anki' not in p]
            clean_env['PATH'] = os.pathsep.join(clean_paths)
            
        python_cmd = None
        commands_to_try = ["py", "python", "python3"]
        
        process = None
        for cmd in commands_to_try:
            try:
                process = subprocess.run(
                    [cmd, worker_script, image_path],
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    errors='replace',
                    env=clean_env
                )
                
                # If it succeeded, or if it failed with something OTHER than ModuleNotFoundError for PIL/torch, 
                # we keep this process result.
                if process.returncode == 0 or "ModuleNotFoundError" not in process.stderr:
                    python_cmd = cmd
                    break
            except FileNotFoundError:
                continue
                
        if not process:
            raise Exception("Could not find any python executable in the system PATH.")
            
        if process.returncode != 0:
            error_msg = f"Worker failed (code {process.returncode}) using command '{python_cmd}'. Stderr: {process.stderr}"
            raise Exception(error_msg)
            
        # Parse output for our specific prefix to avoid huggingface warnings
        for line in process.stdout.splitlines():
            if line.startswith("EASYOCR_RESULT:"):
                result_json = line.replace("EASYOCR_RESULT:", "", 1)
                regions = json.loads(result_json)
                
                # Apply size filters
                min_width = 4
                min_height = 4
                
                filtered_regions = []
                for r in regions:
                    if r['width'] < min_width or r['height'] < min_height:
                        continue
                    filtered_regions.append(r)
                    
                return filtered_regions
                
            elif line.startswith("EASYOCR_ERROR:"):
                error_msg = line.replace("EASYOCR_ERROR:", "", 1)
                raise Exception(f"EasyOCR Error: {error_msg}")
                
        # If we get here, we didn't find the result
        raise Exception(f"No result found in EasyOCR output. Stdout: {process.stdout[:500]}")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise e  # Propagate error so message_handler can show it to the user
