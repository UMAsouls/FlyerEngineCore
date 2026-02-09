import sys
import subprocess
import os
import platform
import venv

# 設定
VENV_DIR = ".venv"
REQUIREMENTS = "requirements.txt"
BUILD_TYPES = ["Release", "Debug"]

def run_command(command, cwd=None, env=None):
    """コマンド実行ヘルパー"""
    try:
        subprocess.check_call(command, cwd=cwd, env=env, shell=(sys.platform == "win32"))
    except subprocess.CalledProcessError as e:
        print(f"Error executing: {' '.join(command)}")
        sys.exit(1)

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    venv_path = os.path.join(root_dir, VENV_DIR)

    # 1. venv の作成
    if not os.path.exists(venv_path):
        print(f"Creating virtual environment in {VENV_DIR}...")
        venv.create(venv_path, with_pip=True)
    
    # OSごとのバイナリパス解決
    if platform.system() == "Windows":
        bin_dir = os.path.join(venv_path, "Scripts")
        executable_suffix = ".exe"
    else: # Linux / Mac
        bin_dir = os.path.join(venv_path, "bin")
        executable_suffix = ""

    pip_exe = os.path.join(bin_dir, "pip" + executable_suffix)
    conan_exe = os.path.join(bin_dir, "conan" + executable_suffix)
    
    # 環境変数の準備 (venvを有効化するのと同義)
    env = os.environ.copy()
    env["PATH"] = bin_dir + os.pathsep + env["PATH"]
    # 仮想環境内であることを明示
    env["VIRTUAL_ENV"] = venv_path

    # 2. Python依存パッケージ (Conan) のインストール
    print("Installing Python dependencies (Conan)...")
    run_command([pip_exe, "install", "-r", REQUIREMENTS], cwd=root_dir, env=env)

    # 3. Conanプロファイルの検出 (初回のみ)
    # 既にプロファイルがある場合はスキップしたり、強制上書きするロジックを入れても良い
    print("Detecting Conan profile...")
    try:
        # profileが存在しない場合のみ作成するようにチェックを入れても良い
        run_command([conan_exe, "profile", "detect", "--force"], cwd=root_dir, env=env)
    except:
        pass # 既に存在する場合などのハンドリング

    # 4. Conanインストール (Release と Debug 両方回す)
    print("--- Installing C++ dependencies via Conan ---")
    for b_type in BUILD_TYPES:
        print(f"\n[ Setup for {b_type} ]")
        run_command([
            conan_exe, "install", ".", 
            "--build=missing", 
            f"-s", f"build_type={b_type}"  # ★ここで明示的に指定
        ], cwd=root_dir, env=env)

    print("\n" + "="*50)
    print("Setup Complete!")
    print(f"Activate venv: source {VENV_DIR}/bin/activate (or {VENV_DIR}\\Scripts\\activate)")
    print("-" * 30)
    print("Build commands:")
    
    # OS/Generatorによって推奨されるプリセット名が変わります
    if platform.system() == "Windows":
        # Visual Studio (Multi-Config) の場合
        print("  Build Debug:   cmake --build --preset conan-default --config Debug")
        print("  Build Release: cmake --build --preset conan-default --config Release")
    else:
        # Ninja / Make (Single-Config) の場合
        print("  Build Debug:   cmake --preset conan-debug  && cmake --build --preset conan-debug")
        print("  Build Release: cmake --preset conan-release && cmake --build --preset conan-release")
    print("="*50)

if __name__ == "__main__":
    main()