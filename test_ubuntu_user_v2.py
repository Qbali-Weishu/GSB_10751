#!/usr/bin/env python3
import paramiko
import time
import os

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
    client.connect(host, username=user, password=password, timeout=10, allow_agent=False, look_for_keys=False)
    return client

def run_command(client, command, timeout=30):
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    exit_status = stdout.channel.recv_exit_status()
    output = stdout.read().decode('utf-8')
    error = stderr.read().decode('utf-8')
    return exit_status, output, error

def run_background(client, command):
    transport = client.get_transport()
    channel = transport.open_session()
    channel.exec_command(command)
    time.sleep(0.5)
    channel.close()
    return 0, "", ""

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
    USER = "ubuntu"
    WORK_DIR = "/home/ubuntu/zombie_test"
    
    if not PASSWORD:
        print("Error: Password not found in .env file")
        return
    
    print(f"=== Connecting to {USER}@{HOST} ===")
    try:
        client = create_ssh_client(HOST, USER, PASSWORD)
        print(f"Connected successfully as {USER}")
    except Exception as e:
        print(f"Failed to connect: {e}")
        return
    
    print(f"\n=== Step 1: Creating working directory {WORK_DIR} ===")
    exit_status, output, error = run_command(client, f"mkdir -p {WORK_DIR}")
    print(f"Directory created")
    
    print("\n=== Step 2: Copying files to remote server ===")
    local_files = [
        "/Volumes/Data/PROJECT/GSB/26_5_3/10751/zombie_reaper.py",
        "/Volumes/Data/PROJECT/GSB/26_5_3/10751/zombie_generator.c"
    ]
    sftp_copy_files(client, local_files, WORK_DIR)
    print("Files copied")
    
    print("\n=== Step 3: Compiling zombie generator ===")
    exit_status, output, error = run_command(client, f"cd {WORK_DIR} && gcc -o zombie_generator zombie_generator.c")
    if exit_status != 0:
        print(f"Compilation failed: {error}")
        client.close()
        return
    print("Compilation successful")
    
    print("\n=== Step 4: Checking initial zombie processes ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print("Initial zombie processes:")
    print(output.strip())
    
    print("\n" + "="*60)
    print("=== TEST 1: --once mode ===")
    print("="*60)
    
    print("\n=== Step 5: Starting zombie generator in background ===")
    bg_cmd = f"cd {WORK_DIR} && nohup ./zombie_generator > zombie_output.log 2>&1 &"
    run_background(client, bg_cmd)
    print("Generator started")
    time.sleep(2)
    
    exit_status, output, error = run_command(client, "ps aux | grep zombie_generator | grep -v grep")
    print(f"Running generator processes:\n{output.strip() if output else 'None'}")
    
    print("\n=== Step 6: Waiting 3 seconds for zombie to appear ===")
    time.sleep(3)
    
    print("\n=== Step 7: Checking zombie processes after generator started ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print("Zombie processes:")
    print(output.strip())
    
    print("\n=== Step 8: Running zombie_reaper.py --once ===")
    log_file_once = f"{WORK_DIR}/zombie_reaper_once.log"
    cmd = f"cd {WORK_DIR} && python3 zombie_reaper.py --once --log {log_file_once}"
    print(f"Command: {cmd}")
    exit_status, output, error = run_command(client, cmd, timeout=60)
    print(f"Exit status: {exit_status}")
    print("Output:")
    print(output)
    if error:
        print("Errors:")
        print(error)
    
    print("\n=== Step 9: Waiting 3 seconds for processes to be reaped ===")
    time.sleep(3)
    
    print("\n=== Step 10: Checking zombie processes after reaper ran ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print("Zombie processes after reaper:")
    print(output.strip())
    
    print("\n=== Step 11: Checking reaper log file (--once mode) ===")
    exit_status, output, error = run_command(client, f"cat {log_file_once} 2>/dev/null || echo 'Log_file_not_found'")
    print("Log content:")
    print(output)
    
    print("\n" + "="*60)
    print("=== TEST 2: --daemon mode ===")
    print("="*60)
    
    print("\n=== Step 12: Killing any existing zombie generator and reaper ===")
    run_command(client, "pkill -9 -f zombie_generator 2>/dev/null || true")
    run_command(client, "pkill -9 -f zombie_reaper 2>/dev/null || true")
    time.sleep(2)
    
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print(f"Zombies after cleanup: {output.strip()}")
    
    print("\n=== Step 13: Starting a new zombie generator ===")
    bg_cmd2 = f"cd {WORK_DIR} && nohup ./zombie_generator > zombie_output2.log 2>&1 &"
    run_background(client, bg_cmd2)
    print("Generator started")
    time.sleep(4)
    
    print("\n=== Step 14: Checking zombie exists ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print("Zombie processes:")
    print(output.strip())
    
    print("\n=== Step 15: Starting zombie_reaper.py in daemon mode (short interval) ===")
    log_file_daemon = f"{WORK_DIR}/zombie_reaper_daemon.log"
    pid_file = f"{WORK_DIR}/zombie_reaper.pid"
    
    bg_cmd3 = f"cd {WORK_DIR} && nohup python3 zombie_reaper.py --interval 5 --log {log_file_daemon} --pid-file {pid_file} > daemon_output.log 2>&1 &"
    print(f"Starting daemon with: {bg_cmd3}")
    run_background(client, bg_cmd3)
    print("Daemon started")
    
    print("\n=== Step 16: Waiting 8 seconds for daemon to scan ===")
    for i in range(8):
        time.sleep(1)
        print(f"  ... {i+1}/8 seconds")
    
    print("\n=== Step 17: Checking zombie processes after daemon scan ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print("Zombie processes:")
    print(output.strip())
    
    print("\n=== Step 18: Checking daemon log file ===")
    exit_status, output, error = run_command(client, f"cat {log_file_daemon} 2>/dev/null || echo 'Log_file_not_found'")
    print("Log content:")
    print(output)
    
    print("\n=== Step 19: Checking if daemon is still running ===")
    exit_status, output, error = run_command(client, "ps aux | grep zombie_reaper | grep -v grep")
    print(f"Reaper processes:\n{output.strip() if output else 'None'}")
    
    print("\n=== Step 20: Stopping daemon ===")
    run_command(client, f"pkill -9 -f 'zombie_reaper.py' 2>/dev/null || true")
    run_command(client, f"pkill -9 -f zombie_generator 2>/dev/null || true")
    time.sleep(1)
    
    print("\n=== FINAL CHECK ===")
    exit_status, output, error = run_command(client, "ps aux | grep ' Z ' | grep -v grep || echo 'No_zombies'")
    print(f"Final zombie count: {output.strip()}")
    
    exit_status, output, error = run_command(client, "ps aux | grep -E 'zombie_(reaper|generator)' | grep -v grep")
    print(f"Remaining test processes:\n{output.strip() if output else 'None'}")
    
    print("\n=== Test completed ===")
    client.close()

if __name__ == '__main__':
    main()
