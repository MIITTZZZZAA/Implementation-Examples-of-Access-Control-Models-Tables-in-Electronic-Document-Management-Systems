import subprocess
import time
import sys
import os


def run_script():
    while True:
        print("Starting script.py")
        process = subprocess.Popen([sys.executable, 'script.py'])
        process.wait()
        print("Script.py exited, restarting...")
        time.sleep(1)

if __name__ == '__main__':
    try:
        os.system("cls")
        run_script()
    except KeyboardInterrupt:
        print("Watchdog stopped by user.")