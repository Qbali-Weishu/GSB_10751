#!/usr/bin/env python3
import paramiko
import time
import subprocess
import os
import re

def read_env_file(env_file_path):
    env_vars = {}
    with open(env_file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    return env_vars

def create_ssh_client(host, user, password):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(host, username=user, password=password, timeout=10, allow_agent=False, look_for_keys=False)
        return client
    except paramiko.ssh_exception.AuthenticationException as e:
        print(f"Authentication failed: {e}")
        print(f"Attempted with username: {user}")
        print(f"Password length: {len(password)}")
        raise
    except Exception as e:
        print(f"Connection failed: {e}")
        raise

def run_command(client, command, timeout=30):
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    exit_status = stdout.channel.recv_exit_status()
    output = stdout.read().decode('utf-8')
    error = stderr.read().decode('utf-8')
    return exit_status, output, error

def sftp_copy_files(client, local_files, remote_dir):
    sftp = client.open_sftp()
    try:
        sftp.stat(remote_dir)
    except FileNotFoundError:
        sftp.mkdir(remote_dir)
    
    for local_file in local_files:
        remote_path = f"{remote_dir}/{os.path.basename(local_file)}"
        print(f"  Copying {local_file} to {remote_path}")
        sftp.put(local_file, remote_path)
    
    sftp.close()

def main():
    env_file = "/Volumes/Data/PROJECT/GSB/26_5_3/10751/.env"
    env_vars = read_env_file(env_file)
    
    HOST = env_vars.get('host', '101.43.65.175')
    PASSWORD = env_vars.get('password', '')
    USER = "root"
    WORK_DIR = "/root/zombie_test"
    
    if not PASSWORD:
        print("Error: Password not found in .env file")
        return
    
    print(f"Read from .env file:")
    print(f"  Host: {HOST}")
    print(f"  User: {USER}")
    print(f"  Password length: {len(PASSWORD)}")
    print(f"  Password (first 5 chars): {PASSWORD[:5]}...")
    
    print("\n=== Step 1: Connecting to remote server ===")
    try:
        client = create_ssh_client(HOST, USER, PASSWORD)
        print(f"Connected to {USER}@{HOST}")
    except Exception as e:
        print(f"Failed to connect: {e}")
        return
    
    print("\n=== Step 2: Creating working directory ===")
    exit_status, output, error = run_command(client, f"mkdir -p {WORK_DIR}")
    print(f"Directory created: {WORK_DIR}")
    
    print("\n=== Step 3: Copying files to remote server ===")
    local_files = [
        "/Volumes/Data/PROJECT/GSB/26_5_3/10751/zombie_reaper.py",
        "/Volumes/Data/PROJECT/GSB/26_5_3/10751/zombie_generator.c"
    ]
    sftp_copy_files(client, local_files, WORK_DIR)
    print("Files copied successfully")
    
    print("\n=== Step 4: Compiling zombie generator ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && gcc -o zombie_generator zombie_generator.c")
    if exit_status != 0:
        print(f"Compilation failed: {error}")
        client.close()
        return
    print("Compilation successful")
    
    print("\n=== Step 5: Checking initial zombie processes ===")
    exit_status, output, error = run_command(client, "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'")
    print("Initial zombie processes:")
    print(output if output else "None")
    
    print("\n=== Step 6: Starting zombie generator in background ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && nohup ./zombie_generator > zombie_output.log 2>&1 &")
    print("Zombie generator started in background")
    
    print("\n=== Step 7: Waiting 3 seconds for zombie to appear ===")
    time.sleep(3)
    
    print("\n=== Step 8: Checking zombie processes after generator started ===")
    exit_status, output, error = run_command(client, "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'")
    print("Zombie processes after starting generator:")
    print(output if output else "None")
    
    print("\n=== Step 9: Running zombie reaper once ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && python3 zombie_reaper.py --once --log zombie_reaper.log 2>&1")
    print("Reaper output:")
    print(output)
    if error:
        print("Errors:")
        print(error)
    
    print("\n=== Step 10: Waiting 2 seconds for processes to be reaped ===")
    time.sleep(2)
    
    print("\n=== Step 11: Checking zombie processes after reaper ran ===")
    exit_status, output, error = run_command(client, "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'")
    print("Zombie processes after reaper:")
    print(output if output else "None")
    
    print("\n=== Step 12: Checking reaper log file ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && cat zombie_reaper.log 2>/dev/null || echo 'Log file not found'")
    print("Reaper log content:")
    print(output)
    
    print("\n=== Step 13: Checking generator output ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && cat zombie_output.log 2>/dev/null || echo 'Generator output not found'")
    print("Generator output:")
    print(output)
    
    print("\n=== Test completed ===")
    client.close()

if __name__ == '__main__':
    main()
