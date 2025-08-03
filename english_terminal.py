# english_terminal.py
# Phase 3.3: Final version with shortcuts and a corrected safety function.

import argparse
import subprocess
import sys
import json
import os
import re
from typing import Tuple, Optional
from datetime import datetime

import google.generativeai as genai
from colorama import init, Fore, Style

HISTORY_FILE = "jasmine_history.log"

SHORTCUTS = {
    'clone': 'git clone {}',
    'code': 'code {}',
    'rundev': 'npm run dev',
    'pip': 'pip {}',
}

JASMINE_BANNER = r"""
    __       _             _             
   / /  __ _| |__  _ __ __| | ___ _ __   
  / /  / _` | '_ \| '__/ _` |/ _ \ '_ \  
 / /__| (_| | |_) | | | (_| |  __/ | | | 
 \____/\__,_|_.__/|_|  \__,_|\___|_| |_| 
                                        
"""

DANGEROUS_COMMAND_PATTERNS = [
    (r"\b(rm|del|rd|rmdir)\b.*\s(-r|-rf|/s|/f)", "Recursive deletion (rm, del, rd, rmdir with flags) is blocked."),
    (r"\b(sudo|su|runas)\b", "Privilege escalation (sudo, su, runas) is blocked."),
    (r"\b(mv|move|cp|copy)\s+.*\s+(/etc|/boot|C:\\Windows)", "Modifying critical system directories is blocked."),
    (r"\b(format|mkfs|fdisk|diskpart)\b", "Disk formatting commands are blocked."),
    (r"\b(shutdown|reboot|halt)\b", "System shutdown/reboot commands are blocked."),
    (r"curl\s+.*\s*\|\s*(bash|sh)", "Piping remote scripts directly to shell is blocked for security."),
    (r"wget\s+.*\s*\|\s*(bash|sh)", "Piping remote scripts directly to shell is blocked for security."),
    (r":\(\)\{:\|:&};:", "Fork bomb detected. This is a denial-of-service attack."),
]

# --- CORRECTED FUNCTION ---
def are_commands_safe(commands: str) -> Tuple[bool, Optional[str]]:
    """
    Scans generated commands against a blacklist of dangerous patterns.
    """
    for line in commands.strip().split('\n'):
        if not line.strip(): continue
        for pattern, reason in DANGEROUS_COMMAND_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                return (False, f"{reason} (Triggered by: '{line.strip()}')")
    # FIX APPLIED HERE: This guarantees the function always returns a tuple.
    return (True, None)

def handle_shortcut(instruction_list: list) -> Optional[str]:
    """
    Checks if the user's input corresponds to a shortcut and builds the command.
    """
    if not instruction_list: return None
    keyword = instruction_list[0].lower()
    if keyword in SHORTCUTS:
        template = SHORTCUTS[keyword]
        arguments = instruction_list[1:]
        if '{}' in template:
            if not arguments:
                print(Fore.YELLOW + f"[!] Shortcut '{keyword}' requires an argument.")
                return None
            return template.format(' '.join(arguments))
        else:
            return template
    return None

def log_command(instruction: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {instruction}\n"
    try:
        with open(HISTORY_FILE, 'a') as f: f.write(log_entry)
    except IOError as e:
        print(Fore.RED + f"Could not write to history file: {e}", file=sys.stderr)

def show_history():
    print(Style.BRIGHT + "\n--- Command History ---")
    if not os.path.exists(HISTORY_FILE):
        print(Fore.YELLOW + "No history found.")
        return
    try:
        with open(HISTORY_FILE, 'r') as f: print(Fore.CYAN + f.read().strip())
    except IOError as e:
        print(Fore.RED + f"Could not read history file: {e}", file=sys.stderr)

class ApiAggregator:
    def __init__(self, config_path='config.json'):
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        with open(config_path) as f:
            config = json.load(f)
            self.api_keys = config.get("api_keys", [])
        if not self.api_keys:
            raise ValueError("No API keys found in the configuration file.")
        self.current_key_index = 0
        print(Fore.BLUE + f"[*] ApiAggregator loaded {len(self.api_keys)} keys.")
    def get_next_key(self):
        key = self.api_keys[self.current_key_index]
        self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
        print(Fore.BLUE + f"[*] Using API key ending with '...{key[-4:]}' (Index {self.current_key_index})")
        return key

def get_commands_from_llm(instruction: str, aggregator: ApiAggregator, os_name: str) -> str:
    try:
        api_key = aggregator.get_next_key()
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash-latest')
        os_example_command = "ls -a" if os_name in ["Linux", "macOS"] else "dir /a"
        prompt = (f"Your ONLY task is to convert a user's instruction into a shell command for the '{os_name}' operating system...\n"
                  "DO NOT provide any explanations, apologies, conversational text, or markdown...\n"
                  f"Instruction: {instruction}\n"
                  "Commands:")
        print(Fore.BLUE + "[*] Sending request to Gemini API...")
        response = model.generate_content(prompt)
        if response.parts: return response.text.strip().strip('`').strip()
        else:
            print(Fore.RED + "[!] The model generated a response, but it was empty or blocked.", file=sys.stderr)
            return f"# The model's response for '{instruction}' was blocked or empty."
    except Exception as e:
        print(Fore.RED + f"[!!!] Failed to call Gemini API: {e}", file=sys.stderr)
        return ""

def get_os_name() -> str:
    if sys.platform == "win32": return "Windows"
    if sys.platform == "darwin": return "macOS"
    if sys.platform.startswith("linux"): return "Linux"
    return "Unknown"

def main():
    init(autoreset=True)
    print(Fore.MAGENTA + Style.BRIGHT + JASMINE_BANNER)

    parser = argparse.ArgumentParser(description="A CLI to execute natural language instructions.")
    parser.add_argument('--history', action='store_true', help="Show the command history log.")
    parser.add_argument("instruction", type=str, nargs='*', help="The natural language instruction or shortcut.")
    args = parser.parse_args()

    if args.history:
        show_history()
        sys.exit(0)
    if not args.instruction:
        print(Fore.YELLOW + "No instruction provided. Use '--history' to view log or provide a command.")
        parser.print_help()
        sys.exit(1)

    commands_to_execute = None
    user_instruction = " ".join(args.instruction)

    shortcut_command = handle_shortcut(args.instruction)
    if shortcut_command:
        print(Fore.CYAN + f"[*] Shortcut '{args.instruction[0]}' detected. Bypassing LLM.")
        commands_to_execute = shortcut_command
    else:
        try:
            api_aggregator = ApiAggregator()
        except (FileNotFoundError, ValueError) as e:
            print(Fore.RED + f"[!!!] Error initializing API aggregator: {e}", file=sys.stderr)
            sys.exit(1)
        os_name = get_os_name()
        print(Fore.BLUE + f"[*] Detected Operating System: {os_name}")
        commands_to_execute = get_commands_from_llm(user_instruction, api_aggregator, os_name)

    if not commands_to_execute or not commands_to_execute.strip():
        print(Fore.RED + "[!] Could not generate a command. Exiting.")
        sys.exit(1)

    is_safe, reason = are_commands_safe(commands_to_execute)
    if not is_safe:
        print(Fore.RED + "\n--- DANGEROUS COMMAND BLOCKED ---", file=sys.stderr)
        print(Fore.RED + f"Reason: {reason}\n", file=sys.stderr)
        sys.exit(1)
    
    print(Style.BRIGHT + "\n--- Proposed Commands (Safety Check Passed) ---")
    print(Fore.YELLOW + commands_to_execute)
    print(Style.BRIGHT + "-----------------------------------------------")

    try:
        confirm = input("Execute these commands? [y/N]: ")
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n[!] User cancelled. Exiting.")
        sys.exit(1)

    if confirm.lower() == 'y':
        print(Fore.CYAN + "\n--- Executing ---")
        log_command(user_instruction)
        try:
            result = subprocess.run(commands_to_execute, shell=True, capture_output=True, text=True, check=False)
            if result.stdout:
                print(Style.BRIGHT + "\n--- Execution Output ---")
                print(result.stdout.strip())
            if result.stderr:
                print(Fore.RED + Style.BRIGHT + "\n--- Errors ---", file=sys.stderr)
                print(Fore.RED + result.stderr.strip(), file=sys.stderr)
            exit_code_color = Fore.GREEN if result.returncode == 0 else Fore.YELLOW
            print(exit_code_color + Style.BRIGHT + f"\n--- Completed with exit code: {result.returncode} ---")
        except Exception as e:
            print(Fore.RED + f"[!!!] An unexpected error occurred during execution: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(Fore.YELLOW + "[*] Execution cancelled by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()