import os
import sys
import subprocess
import argparse
import time

def print_header():
    print("="*50)
    print("=== Everllence Tools & HILS Deploy Pipeline ===")
    print("="*50)

def build_cpp():
    print("\n[STEP 1] Compiling C++ ECU Modules...")
    cpp_file = "src/cpp/ecu_limiter.cpp"
    out_file = "src/cpp/ecu_limiter.exe" if os.name == 'nt' else "src/cpp/ecu_limiter.out"
    
    if not os.path.exists(cpp_file):
        print(f"[WARNING] {cpp_file} not found. Skipping C++ build.")
        return True
        
    try:
        # Check if g++ exists
        subprocess.run(["g++", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        print("-> g++ compiler found. Compiling...")
        subprocess.run(["g++", cpp_file, "-o", out_file], check=True)
        print(f"[SUCCESS] C++ compilation successful: {out_file}")
        
        # Test the compiled binary
        print("-> Running C++ ECU Test...")
        result = subprocess.run([f"./{out_file}" if os.name != 'nt' else f"{out_file}"], capture_output=True, text=True)
        print(f"C++ Output: {result.stdout.strip()}")
        return True
    except FileNotFoundError:
        print("[WARNING] 'g++' compiler not found on this system. Toolchain is skipping C++ compilation safely.")
        return True # Soft fail so it doesn't break the user's local testing if they don't have gcc
    except subprocess.CalledProcessError as e:
        print(f"[CRITICAL ERROR] C++ Compilation failed: {e}")
        return False

def run_tests():
    print("\n[STEP 2] Running internal test suite (HILS Physics Core)...")
    result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"])
    if result.returncode != 0:
        print("\n[CRITICAL ERROR] Unit tests failed. Cannot deploy broken simulation.")
        print("ABORTING DEPLOYMENT.")
        return False
    print("[SUCCESS] All unit tests passed.")
    return True

def build_docker():
    print("\n[STEP 3] Building Docker Image (sacos-motor-api:latest)...")
    try:
        subprocess.run(["docker", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        result = subprocess.run(["docker", "build", "-t", "sacos-motor-api:latest", "."])
        if result.returncode == 0:
            print("\n[SUCCESS] Docker image built successfully!")
            return True
        else:
            print("\n[ERROR] Docker build failed.")
            return False
    except FileNotFoundError:
        print("\n[WARNING] Docker is not installed or not running on this machine.")
        print("Skipping Docker build phase.")
        return True

def run_local_api():
    print("\n[LOCAL MODE] Starting FastAPI server on port 8000 via Uvicorn...")
    try:
        subprocess.run([sys.executable, "-m", "uvicorn", "src.api.motor_api:app", "--host", "0.0.0.0", "--port", "8000", "--reload"])
    except KeyboardInterrupt:
        print("\nLocal server stopped by user.")

def main():
    parser = argparse.ArgumentParser(description="SaCoS 5000 Toolchain CLI")
    parser.add_argument("--build-cpp", action="store_true", help="Compile C++ components")
    parser.add_argument("--test", action="store_true", help="Run Python unit tests")
    parser.add_argument("--docker", action="store_true", help="Build Docker image")
    parser.add_argument("--local", action="store_true", help="Run full pipeline and start local server")
    args = parser.parse_args()

    print_header()

    if args.local:
        if not build_cpp(): sys.exit(1)
        if not run_tests(): sys.exit(1)
        if not build_docker(): sys.exit(1)
        run_local_api()
        sys.exit(0)

    if args.build_cpp:
        if not build_cpp(): sys.exit(1)
    
    if args.test:
        if not run_tests(): sys.exit(1)
        
    if args.docker:
        if not build_docker(): sys.exit(1)

    if not any(vars(args).values()):
        parser.print_help()

if __name__ == "__main__":
    main()
