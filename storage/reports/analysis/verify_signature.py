import subprocess

def verify_asc(file_path, asc_path):
    result = subprocess.run(
        ["gpg", "--verify", asc_path, file_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return result.returncode == 0, result.stderr.decode()

