import os
import time
import sys
import re
# pyrefly: ignore [missing-import]
from deep_translator import GoogleTranslator
from colorama import init, Fore, Style
from pypresence import Presence

# Initialize colorama for that sweet terminal styling
init(autoreset=True)

def print_banner():
    """
    Prints a cool ASCII banner for the 'Universal MC Translator'.
    First impressions matter, bro!
    """
    banner = f"""
{Fore.CYAN}{Style.BRIGHT}
  ╔══════════════════════════════════════════════════════════╗
  ║                                                          ║
  ║             {Fore.YELLOW}🌍 ZENITH MINECRAFT TRANSLATOR {Fore.CYAN}            ║
  ║             {Fore.WHITE}        by iandrexcb{Fore.CYAN}              ║
  ║                                                          ║
  ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)

def get_minecraft_path():
    """
    Tries to find the .minecraft directory on Windows automatically.
    Finding your game files so you don't have to, bro.
    """
    appdata = os.environ.get('APPDATA')
    if appdata:
        mc_path = os.path.join(appdata, '.minecraft')
        if os.path.exists(mc_path):
            return mc_path
    return None

def follow_log(filepath):
    """
    Generator that yields new lines from a file as they are added (tail -f style).
    Keeping an eye on that log file in real-time.
    """
    # Open with share mode to avoid locking issues on Windows
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        # Go to the end of the file so we only see new messages
        f.seek(0, os.SEEK_END)
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.1)  # Take a breath, don't burn the CPU
                continue
            yield line

def main():
    print_banner()

    # Get and display all supported languages
    # Let's show them all the options, bro!
    try:
        supported_languages = GoogleTranslator().get_supported_languages(as_dict=True)
        print(f"{Fore.CYAN}[i] {Fore.WHITE}Supported Languages:")
        
        # Sort and format into columns for a clean look
        lang_items = sorted(supported_languages.items())
        cols = 4
        for i in range(0, len(lang_items), cols):
            row = lang_items[i:i+cols]
            row_str = ""
            for name, code in row:
                row_str += f"{Fore.YELLOW}{code:4} {Fore.WHITE}{name[:12]:14}"
            print(row_str)
        print(f"{Fore.BLUE}{'-'*60}")
    except Exception:
        print(f"{Fore.YELLOW}[!] {Fore.WHITE}Could not fetch language list, but you can still enter a code (e.g., tr, en, fr).")

    # Ask the user for the target language
    print(f"{Fore.GREEN}[?] {Fore.WHITE}Enter language code from the list above: ", end="")
    target_lang = input().strip().lower()
    if not target_lang:
        target_lang = 'en'
        print(f"{Fore.YELLOW}[!] {Fore.WHITE}No language entered, defaulting to 'en'.")

    # Find the log file
    mc_path = get_minecraft_path()
    if not mc_path:
        print(f"{Fore.RED}[!] {Fore.WHITE}.minecraft folder not found! Please enter the full path: ", end="")
        mc_path = input().strip()
    
    log_path = os.path.join(mc_path, 'logs', 'latest.log')
    
    if not os.path.exists(log_path):
        print(f"{Fore.RED}[!] {Fore.WHITE}latest.log file not found at: {log_path}")
        print(f"{Fore.YELLOW}[i] {Fore.WHITE}Make sure Minecraft is running and producing logs, bro!")
        return

    print(f"{Fore.CYAN}[i] {Fore.WHITE}Monitoring started: {Fore.YELLOW}{log_path}")
    print(f"{Fore.CYAN}[i] {Fore.WHITE}Target Language: {Fore.YELLOW}{target_lang.upper()}")
    print(f"{Fore.BLUE}{'-'*60}")

    # Set up the translator with auto-detection
    translator = GoogleTranslator(source='auto', target=target_lang)

    # Discord RPC Setup
    rpc = None
    try:
        client_id = "1504881743482716330"
        rpc = Presence(client_id)
        rpc.connect()
        btns = [{"label": "View GitHub Page", "url": "https://github.com/andrebyte/Zenith-Minecraft-Chat-Translator"}]
        rpc.update(state="Translating...", details="Zenith Translator", large_image="zenith", buttons=btns, start=time.time())
    except Exception:
        pass

    try:
        for line in follow_log(log_path):
            # We only care about chat messages
            if '[CHAT]' in line:
                # Extract the actual message content
                match = re.search(r'\[CHAT\]\s*(.*)', line)
                if match:
                    original_msg = match.group(1).strip()
                    
                    # Skip empty messages or system noise
                    if not original_msg:
                        continue

                    try:
                        # Translate the message. Auto-detect is our best friend here.
                        translated = translator.translate(original_msg)

                        # If translation is the same as original, it's likely already in the target language
                        if translated.lower() == original_msg.lower():
                            print(f"{Fore.WHITE}[CHAT] {original_msg}")
                        else:
                            # Show the original message and then the translation below it
                            print(f"{Fore.WHITE}[CHAT] {original_msg}")
                            print(f"{Fore.GREEN}{Style.BRIGHT}  ┗━> {Fore.YELLOW}{translated}")
                            print() # Spacing for readability
                            
                    except Exception as e:
                        # Don't let a bad connection kill the vibe
                        print(f"{Fore.RED}[!] {Fore.WHITE}Waiting for connection or API error... ({str(e)})")
                        time.sleep(2)
                        continue

    except KeyboardInterrupt:
        print(f"\n{Fore.MAGENTA}[i] {Fore.WHITE}Shutting down... See you later, bro! 👋")

if __name__ == "__main__":
    main()
