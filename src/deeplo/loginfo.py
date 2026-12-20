from colorama import *

def warn(text):
    print(Fore.YELLOW + f"[WARN] {text}" + Fore.RESET)
def log(text):
    print(Fore.BLUE + f"[LOG] {text}" + Fore.RESET)
def err(text):
    print(Fore.RED + f"[ERR] {text}" + Fore.RESET)
def good(text):
    print(Fore.GREEN + f"[DONE] {text}" + Fore.RESET)