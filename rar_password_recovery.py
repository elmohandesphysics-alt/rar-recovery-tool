import PySimpleGUI as sg
import os
import subprocess
from itertools import permutations, combinations, product
import threading
import time
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial

def get_unrar_path():
    """Get the path to UnRAR executable in the current directory"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    unrar_path = os.path.join(current_dir, 'UnRAR.exe')
    return unrar_path

def generate_combinations(keywords):
    """Generate different password combinations from given keywords"""
    password_combinations = set()
    
    # Split keywords by comma and strip whitespace
    keywords = [k.strip() for k in keywords.split(',')]
    
    # Add original keywords and their case variations
    for k in keywords:
        password_combinations.add(k)  # normal (user)
        password_combinations.add(k.upper())  # USER
        password_combinations.add(k.lower())  # user
        password_combinations.add(k.capitalize())  # User
    
    # Common separators to try (including empty string for direct concatenation)
    separators = ['', '_', '-', '.']
    
    def get_case_variations(word):
        """Get different case variations of a word"""
        return [
            word,           # normal (user)
            word.upper(),   # uppercase (USER)
            word.lower(),   # lowercase (user)
            word.capitalize() # first letter capital (User)
        ]
    
    # Helper function to generate mixed combinations
    def add_mixed_combinations(word_list):
        # Try all possible orderings of the selected words
        for words in permutations(word_list):
            # For each word ordering, try different case variations
            base_variations = [get_case_variations(w) for w in words]
            # Generate all combinations of case variations
            for case_variation in product(*base_variations):
                # Join directly
                password_combinations.add(''.join(case_variation))
                # Join with separators
                for sep in separators[1:]:  # Skip empty separator as we did direct join above
                    password_combinations.add(sep.join(case_variation))
    
    # Try all possible subcombinations of words (2 or more words)
    for length in range(2, len(keywords) + 1):
        # Get all possible combinations of 'length' words
        for word_subset in combinations(keywords, length):
            add_mixed_combinations(word_subset)
            
        # Also try all permutations of each subset size
        for word_subset in combinations(keywords, length):
            for perm in permutations(word_subset):
                # Try direct concatenation with different cases
                for cases in product(*[get_case_variations(w) for w in perm]):
                    password_combinations.add(''.join(cases))
    
    return list(password_combinations)

def try_password_worker(args):
    """Worker function for parallel password checking"""
    rar_path, password, unrar_path = args
    try:
        process = subprocess.Popen(
            [unrar_path, 't', '-p' + password, rar_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        stdout, stderr = process.communicate()
        return password if process.returncode == 0 else None
    except Exception as e:
        return None

def chunk_passwords(passwords, chunk_size=1000):
    """Split passwords into chunks for parallel processing"""
    for i in range(0, len(passwords), chunk_size):
        yield passwords[i:i + chunk_size]

def password_cracker_thread(rar_path, passwords, window, stop_flag, values):
    """Thread function for password cracking with multiprocessing"""
    total = len(passwords)
    processed = 0
    found_password = None
    unrar_path = get_unrar_path()
    executor = None
    
    if not os.path.exists(unrar_path):
        sg.popup_error('UnRAR.exe not found in the application directory!')
        return
    
    try:
        # Get number of processes from UI setting
        num_processes = int(values['-CORES-'])
        
        # Create a partial function with fixed arguments
        worker_func = partial(try_password_worker)
        
        # Process passwords in chunks to update progress more frequently
        executor = ProcessPoolExecutor(max_workers=num_processes)
        for password_chunk in chunk_passwords(passwords):
            if stop_flag[0]:
                break
                
            # Prepare arguments for each password in chunk
            chunk_args = [(rar_path, pwd, unrar_path) for pwd in password_chunk]
            
            # Process chunk in parallel
            results = executor.map(worker_func, chunk_args)
            for i, result in enumerate(results):
                if stop_flag[0]:
                    break
                    
                current_password = password_chunk[i]
                processed += 1
                progress = (processed / total) * 100
                
                window.write_event_value('-PROGRESS-', progress)
                window.write_event_value('-CURRENT_PASSWORD-', current_password)
                
                if result:  # Password found
                    window.write_event_value('-PASSWORD_FOUND-', result)
                    return
            
            if stop_flag[0]:
                break
                
        # If we've tried all passwords and found nothing
        if processed >= total and not stop_flag[0]:
            window.write_event_value('-NO_PASSWORD-', None)
                
    except Exception as e:
        window.write_event_value('-ERROR-', str(e))
    finally:
        # Clean shutdown of process pool
        if executor:
            executor.shutdown(wait=False, cancel_futures=True)
        if stop_flag[0]:
            window.write_event_value('-STOPPED-', None)

def create_main_window():
    """Create the main application window"""
    sg.theme('LightGrey1')
    
    cpu_count = multiprocessing.cpu_count()
    default_cores = max(1, cpu_count - 1)
    
    layout = [
        [sg.Text('RAR Password Recovery Tool', font=('Helvetica', 20), pad=(0, 20))],
        
        [sg.Frame('File Selection', [
            [sg.Text('Select RAR File:', size=(15, 1)), 
             sg.Input(key='-RAR_PATH-', size=(40, 1)), 
             sg.FileBrowse(file_types=(("RAR Files", "*.rar"),))],
        ], pad=(0, 10))],
        
        [sg.Frame('Password Information', [
            [sg.Text('Enter keywords (comma-separated):', size=(28, 1))],
            [sg.Multiline(key='-KEYWORDS-', size=(60, 3), 
                         tooltip='Enter keywords separated by commas\nExample: user,2023,admin,1234')],
        ], pad=(0, 10))],
        
        [sg.Frame('Performance Settings', [
            [sg.Text(f'Your CPU has {cpu_count} cores', font=('Helvetica', 10, 'bold'))],
            [sg.Text('CPU Cores to use:', size=(15, 1)),
             sg.Slider(range=(1, cpu_count), default_value=default_cores,
                      orientation='h', size=(20, 15), key='-CORES-')],
            [sg.Text('⚠️ WARNING:', text_color='red', font=('Helvetica', 8, 'bold')),
             sg.Text('High CPU usage may cause system slowdown', text_color='red', font=('Helvetica', 8))],
            [sg.Text('• Leave at least 1 core free for system stability', font=('Helvetica', 8))],
            [sg.Text('• More cores = Faster recovery but higher CPU/temperature', font=('Helvetica', 8))],
            [sg.Text('• Using all cores is at your own risk!', text_color='red', font=('Helvetica', 8, 'bold'))],
        ], pad=(0, 10))],
        
        [sg.Frame('Progress', [
            [sg.Text('Current Password:', size=(15, 1)), 
             sg.Text('', key='-CURRENT-', size=(40, 1))],
            [sg.ProgressBar(100, orientation='h', size=(50, 20), key='-PROGRESS_BAR-')],
        ], pad=(0, 10))],
        
        [sg.Button('Start Recovery', key='-START-', size=(15, 1)),
         sg.Button('Stop', key='-STOP-', size=(15, 1), disabled=True),
         sg.Button('New Recovery', key='-NEW-', size=(15, 1), disabled=True),
         sg.Button('Exit', size=(15, 1))],
        
        [sg.Text('', key='-STATUS-', size=(60, 1), text_color='green')],
    ]
    
    return sg.Window('RAR Password Recovery', 
                    layout, 
                    finalize=True, 
                    resizable=True,
                    element_justification='center')

def main():
    window = create_main_window()
    cracking_thread = None
    stop_flag = [False]
    
    def force_stop():
        """Force stop all operations and cleanup"""
        stop_flag[0] = True
        if cracking_thread and cracking_thread.is_alive():
            cracking_thread.join(timeout=0.5)  # Wait briefly for thread to stop
        window.close()
        os._exit(0)  # Force exit to ensure all processes are terminated
    
    def reset_ui():
        """Reset UI elements for new recovery"""
        window['-RAR_PATH-'].update('')
        window['-KEYWORDS-'].update('')
        window['-CURRENT-'].update('')
        window['-PROGRESS_BAR-'].update(0)
        window['-STATUS-'].update('')
        window['-START-'].update(disabled=False)
        window['-STOP-'].update(disabled=True)
        window['-NEW-'].update(disabled=True)
    
    while True:
        try:
            event, values = window.read()
            
            if event == sg.WIN_CLOSED or event == 'Exit':
                force_stop()
                
            elif event == '-START-':
                rar_path = values['-RAR_PATH-']
                keywords = values['-KEYWORDS-'].strip()
                
                if not rar_path or not os.path.exists(rar_path):
                    sg.popup_error('Please select a valid RAR file!')
                    continue
                    
                if not keywords:
                    sg.popup_error('Please enter at least one keyword!')
                    continue
                
                # Warn if using too many cores
                cpu_count = multiprocessing.cpu_count()
                selected_cores = int(values['-CORES-'])
                if selected_cores >= cpu_count:
                    if not sg.popup_yes_no(
                        'CPU Usage Warning\n\n'
                        '⚠️ You are about to use ALL CPU cores!\n\n'
                        '• This may cause system slowdown\n'
                        '• Your PC may become less responsive\n'
                        '• CPU temperature will increase\n'
                        '• Other programs may run slower\n\n'
                        'Use at your own risk! Continue anyway?',
                        title='⚠️ High CPU Usage Warning',
                        button_color=('white', 'red')):
                        continue
                elif selected_cores >= cpu_count - 1:
                    if not sg.popup_yes_no(
                        'CPU Usage Warning\n\n'
                        '⚠️ You are using most of your CPU cores!\n\n'
                        '• System might become less responsive\n'
                        '• Consider leaving more cores free\n\n'
                        'Continue anyway?',
                        title='CPU Usage Warning'):
                        continue
                
                # Reset stop flag
                stop_flag[0] = False
                
                # Generate password combinations
                passwords = generate_combinations(keywords)
                window['-STATUS-'].update(f'Password recovery started... Testing {len(passwords)} combinations')
                window['-START-'].update(disabled=True)
                window['-STOP-'].update(disabled=False)
                window['-NEW-'].update(disabled=True)
                
                # Start password cracking thread
                cracking_thread = threading.Thread(
                    target=password_cracker_thread,
                    args=(rar_path, passwords, window, stop_flag, values),
                    daemon=True
                )
                cracking_thread.start()
                
            elif event == '-STOP-':
                stop_flag[0] = True
                window['-STOP-'].update(disabled=True)
                window['-STATUS-'].update('Stopping... Please wait...')
                if cracking_thread and cracking_thread.is_alive():
                    cracking_thread.join(timeout=0.5)
                window['-NEW-'].update(disabled=False)
                window['-START-'].update(disabled=False)
                
            elif event == '-NEW-':
                stop_flag[0] = True
                if cracking_thread and cracking_thread.is_alive():
                    cracking_thread.join(timeout=0.5)
                reset_ui()
                
            elif event == '-STOPPED-':
                window['-STATUS-'].update('Recovery stopped by user')
                window['-NEW-'].update(disabled=False)
                window['-START-'].update(disabled=False)
                
            elif event == '-NO_PASSWORD-':
                window['-STATUS-'].update('No password found!', text_color='red')
                window['-STOP-'].update(disabled=True)
                window['-NEW-'].update(disabled=False)
                window['-START-'].update(disabled=False)
                sg.popup_error('No password found!', 'All combinations have been tried.')
                
            elif event == '-PROGRESS-':
                window['-PROGRESS_BAR-'].update(values[event])
                
            elif event == '-CURRENT_PASSWORD-':
                window['-CURRENT-'].update(values[event])
                
            elif event == '-PASSWORD_FOUND-':
                password = values[event]
                window['-STATUS-'].update(f'Password found: {password}', text_color='green')
                window['-STOP-'].update(disabled=True)
                window['-NEW-'].update(disabled=False)
                window['-START-'].update(disabled=True)
                sg.popup('Success!', f'Password found: {password}')
                
            elif event == '-ERROR-':
                error_msg = values[event]
                window['-STATUS-'].update(f'Error: {error_msg}', text_color='red')
                window['-NEW-'].update(disabled=False)
                window['-START-'].update(disabled=False)
                
        except Exception as e:
            sg.popup_error(f'An error occurred: {str(e)}')
            force_stop()
    
    window.close()

if __name__ == '__main__':
    main() 