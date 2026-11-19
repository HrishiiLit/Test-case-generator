"""Dependency detection and automated installation utilities."""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Callable, Optional


def check_python_version() -> Dict[str, Any]:
    """Check python version (requires >= 3.10)."""
    major, minor, micro = sys.version_info[:3]
    valid = (major, minor) >= (3, 10)
    version_str = f"{major}.{minor}.{micro}"
    return {
        "name": "Python",
        "found": True,
        "valid": valid,
        "version": version_str,
        "path": sys.executable,
        "detail": f"Python {version_str} (>= 3.10 required)",
        "can_auto_install": False,
    }


def check_gpp() -> Dict[str, Any]:
    """Check if g++ (C++17 capable) compiler is available."""
    gpp_path = shutil.which("g++")
    if not gpp_path:
        # Check standard MSYS2/MinGW default paths on Windows if not in PATH
        candidates = [
            r"C:\msys64\ucrt64\bin\g++.exe",
            r"C:\msys64\mingw64\bin\g++.exe",
            r"C:\MinGW\bin\g++.exe",
            r"C:\ProgramData\chocolatey\bin\g++.exe",
        ]
        for c in candidates:
            if os.path.exists(c):
                gpp_path = c
                break

    if not gpp_path:
        return {
            "name": "g++ (C++17 Compiler)",
            "found": False,
            "valid": False,
            "version": "Not found",
            "path": None,
            "detail": "g++ compiler not found in PATH",
            "can_auto_install": sys.platform == "win32",
        }

    try:
        proc = subprocess.run(
            [gpp_path, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        first_line = proc.stdout.splitlines()[0] if proc.stdout else "g++ detected"
        match = re.search(r"(\d+(\.\d+)*)", first_line)
        version_str = match.group(1) if match else "Unknown"
        return {
            "name": "g++ (C++17 Compiler)",
            "found": True,
            "valid": True,
            "version": version_str,
            "path": gpp_path,
            "detail": first_line,
            "can_auto_install": False,
        }
    except Exception as e:
        return {
            "name": "g++ (C++17 Compiler)",
            "found": False,
            "valid": False,
            "version": "Error checking",
            "path": gpp_path,
            "detail": str(e),
            "can_auto_install": sys.platform == "win32",
        }


def check_pip_package(package_name: str) -> Dict[str, Any]:
    """Check if a Python package is installed without executing heavy imports."""
    try:
        spec = importlib.util.find_spec(package_name)
        installed = spec is not None
        return {
            "name": f"Python Package: {package_name}",
            "package": package_name,
            "found": installed,
            "valid": installed,
            "detail": "Installed" if installed else "Missing",
            "can_auto_install": not installed,
        }
    except Exception:
        return {
            "name": f"Python Package: {package_name}",
            "package": package_name,
            "found": False,
            "valid": False,
            "detail": "Missing",
            "can_auto_install": True,
        }


def check_docker() -> Dict[str, Any]:
    """Check if Docker is installed (optional fallback)."""
    docker_path = shutil.which("docker")
    if not docker_path:
        return {
            "name": "Docker (Optional)",
            "found": False,
            "valid": False,
            "version": "Not found",
            "path": None,
            "detail": "Not installed (only needed if running in Docker mode)",
            "can_auto_install": False,
        }
    try:
        proc = subprocess.run(
            [docker_path, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return {
            "name": "Docker (Optional)",
            "found": True,
            "valid": True,
            "version": proc.stdout.strip(),
            "path": docker_path,
            "detail": proc.stdout.strip(),
            "can_auto_install": False,
        }
    except Exception as e:
        return {
            "name": "Docker (Optional)",
            "found": False,
            "valid": False,
            "version": "Error",
            "path": docker_path,
            "detail": str(e),
            "can_auto_install": False,
        }


def run_all_checks() -> Dict[str, Any]:
    """Run all dependency checks and return aggregated status."""
    py_status = check_python_version()
    gpp_status = check_gpp()
    ctk_status = check_pip_package("customtkinter")
    clip_status = check_pip_package("pyperclip")
    pyg_status = check_pip_package("pygments")
    docker_status = check_docker()

    core_valid = py_status["valid"] and (gpp_status["valid"] or docker_status["valid"]) and ctk_status["valid"] and clip_status["valid"]

    return {
        "all_valid": core_valid,
        "items": [
            py_status,
            gpp_status,
            ctk_status,
            clip_status,
            pyg_status,
            docker_status,
        ],
        "has_gpp": gpp_status["valid"],
        "has_docker": docker_status["valid"],
    }


def install_pip_packages(packages: list[str], log_callback: Optional[Callable[[str], None]] = None) -> bool:
    """Install specified pip packages using sys.executable."""
    if not packages:
        return True
    cmd = [sys.executable, "-m", "pip", "install", *packages]
    if log_callback:
        log_callback(f"Running: {' '.join(cmd)}\n")

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        if process.stdout:
            for line in process.stdout:
                if log_callback:
                    log_callback(line)
        process.wait()
        return process.returncode == 0
    except Exception as e:
        if log_callback:
            log_callback(f"Error during pip installation: {e}\n")
        return False


def install_gpp_windows(log_callback: Optional[Callable[[str], None]] = None) -> bool:
    """Install g++ on Windows via winget (BrechtSanders.winlibs-llvm-ucrt or MSYS2)."""
    if sys.platform != "win32":
        if log_callback:
            log_callback("Automated g++ install is only supported on Windows via winget.\n")
        return False

    winget_path = shutil.which("winget")
    if not winget_path:
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        candidate = os.path.join(local_app_data, "Microsoft", "WindowsApps", "winget.exe")
        if os.path.exists(candidate):
            winget_path = candidate

    if not winget_path:
        if log_callback:
            log_callback("Windows Package Manager (winget) was not found in PATH.\n")
            log_callback("Please install g++ manually or install MSYS2 from https://www.msys2.org/\n")
        return False

    # Try installing BrechtSanders.winlibs-llvm-ucrt (clean standalone GCC 14 + UCRT)
    cmd = [winget_path, "install", "--id", "BrechtSanders.winlibs-llvm-ucrt", "--accept-package-agreements", "--accept-source-agreements", "--silent"]
    if log_callback:
        log_callback(f"Attempting to install GCC via winget:\n{' '.join(cmd)}\n")

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        if process.stdout:
            for line in process.stdout:
                if log_callback:
                    log_callback(line)
        process.wait()
        if process.returncode == 0:
            if log_callback:
                log_callback("\nGCC installed successfully! You may need to restart the application to refresh PATH.\n")
            return True
        else:
            if log_callback:
                log_callback(f"\nwinget returned exit code {process.returncode}. Trying fallback MSYS2...\n")
            # Fallback MSYS2
            cmd2 = [winget_path, "install", "--id", "MSYS2.MSYS2", "--accept-package-agreements", "--accept-source-agreements"]
            p2 = subprocess.Popen(cmd2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            if p2.stdout:
                for line in p2.stdout:
                    if log_callback:
                        log_callback(line)
            p2.wait()
            return p2.returncode == 0
    except Exception as e:
        if log_callback:
            log_callback(f"Failed to execute installation: {e}\n")
        return False
