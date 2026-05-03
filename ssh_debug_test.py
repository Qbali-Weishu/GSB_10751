#!/usr/bin/env python3
import paramiko
import logging
import sys

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("paramiko")
logger.setLevel(logging.DEBUG)

def read_env_file(env_file_path):
    env_vars = {}
    with open(env_file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    return env_vars

def main():
    env_file = "/Volumes/Data/PROJECT/GSB/26_5_3/10751/.env"
    env_vars = read_env_file(env_file)
    
    HOST = env_vars.get('host', '101.43.65.175')
    PASSWORD = env_vars.get('password', '')
    USER = "root"
    
    if not PASSWORD:
        print("Error: Password not found in .env file")
        return
    
    print(f"Host: {HOST}")
    print(f"User: {USER}")
    print(f"Password length: {len(PASSWORD)}")
    print(f"Password repr: {repr(PASSWORD)}")
    print(f"Password hex: {PASSWORD.encode('utf-8').hex()}")
    
    print("\nAttempting to connect...")
    
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        client.connect(
            HOST, 
            username=USER, 
            password=PASSWORD, 
            timeout=10,
            allow_agent=False,
            look_for_keys=False,
            banner_timeout=10
        )
        
        print("\nConnection successful!")
        
        stdin, stdout, stderr = client.exec_command("whoami && uptime")
        print("\nCommand output:")
        print(stdout.read().decode('utf-8'))
        
        client.close()
        
    except paramiko.ssh_exception.AuthenticationException as e:
        print(f"\nAuthentication failed: {e}")
    except paramiko.ssh_exception.SSHException as e:
        print(f"\nSSH exception: {e}")
    except Exception as e:
        print(f"\nOther exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
