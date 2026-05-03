#!/usr/bin/env python3
import os
import sys
import time
import signal
import logging
import argparse
from datetime import datetime
from pathlib import Path

LOG_FILE = '/var/log/zombie_reaper.log'
PID_FILE = '/var/run/zombie_reaper.pid'

class ZombieReaper:
    def __init__(self, log_file=LOG_FILE, pid_file=PID_FILE, daemon=False):
        self.log_file = log_file
        self.pid_file = pid_file
        self.daemon = daemon
        
        self._setup_logging()
        
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _get_process_state(self, pid):
        try:
            with open(f'/proc/{pid}/stat', 'r') as f:
                stat = f.read()
                parts = stat.split()
                if len(parts) >= 3:
                    state = parts[2]
                    return state
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
        return None
    
    def _get_process_info(self, pid):
        info = {'pid': pid}
        try:
            with open(f'/proc/{pid}/stat', 'r') as f:
                stat = f.read()
                parts = stat.split()
                if len(parts) >= 22:
                    info['state'] = parts[2]
                    info['ppid'] = int(parts[3])
                    info['comm'] = parts[1].strip('()')
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
        
        try:
            with open(f'/proc/{pid}/cmdline', 'r') as f:
                cmdline = f.read().replace('\x00', ' ').strip()
                if cmdline:
                    info['cmdline'] = cmdline
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
        
        return info
    
    def _find_zombie_processes(self):
        zombies = []
        for entry in os.listdir('/proc'):
            if entry.isdigit():
                pid = int(entry)
                state = self._get_process_state(pid)
                if state == 'Z':
                    info = self._get_process_info(pid)
                    zombies.append(info)
        return zombies
    
    def _send_sigchld(self, ppid):
        try:
            os.kill(ppid, signal.SIGCHLD)
            self.logger.info(f"Sent SIGCHLD to parent process PID {ppid}")
            return True
        except (ProcessLookupError, PermissionError) as e:
            self.logger.warning(f"Failed to send SIGCHLD to PID {ppid}: {e}")
            return False
    
    def _kill_process(self, pid):
        try:
            os.kill(pid, signal.SIGTERM)
            self.logger.info(f"Sent SIGTERM to process PID {pid}")
            time.sleep(1)
            try:
                os.kill(pid, 0)
                os.kill(pid, signal.SIGKILL)
                self.logger.info(f"Sent SIGKILL to process PID {pid}")
            except (ProcessLookupError, PermissionError):
                pass
            return True
        except (ProcessLookupError, PermissionError) as e:
            self.logger.warning(f"Failed to kill process PID {pid}: {e}")
            return False
    
    def _reap_zombie(self, zombie):
        pid = zombie['pid']
        ppid = zombie.get('ppid', 0)
        comm = zombie.get('comm', 'unknown')
        
        self.logger.info(f"Found zombie process: PID={pid}, PPID={ppid}, COMM={comm}")
        
        if ppid > 0:
            if self._send_sigchld(ppid):
                time.sleep(1)
                state = self._get_process_state(pid)
                if state != 'Z':
                    self.logger.info(f"Zombie process PID={pid} has been reaped by parent after SIGCHLD")
                    return True
            
            self.logger.info(f"Attempting to kill parent process PID={ppid}")
            self._kill_process(ppid)
            time.sleep(1)
            
            state = self._get_process_state(pid)
            if state != 'Z':
                self.logger.info(f"Zombie process PID={pid} has been reaped after parent was killed")
                return True
        
        self.logger.warning(f"Failed to reap zombie process PID={pid}")
        return False
    
    def scan_once(self):
        self.logger.info("Starting zombie process scan")
        zombies = self._find_zombie_processes()
        
        if not zombies:
            self.logger.info("No zombie processes found")
            return
        
        self.logger.info(f"Found {len(zombies)} zombie process(es)")
        
        for zombie in zombies:
            self._reap_zombie(zombie)
        
        self.logger.info("Scan completed")
    
    def run_daemon(self, interval=60):
        if self.daemon:
            self._daemonize()
        
        self.logger.info(f"Zombie Reaper daemon started with interval {interval} seconds")
        self._write_pid_file()
        
        try:
            while True:
                self.scan_once()
                time.sleep(interval)
        except KeyboardInterrupt:
            self.logger.info("Zombie Reaper daemon stopping")
            self._remove_pid_file()
    
    def _daemonize(self):
        try:
            pid = os.fork()
            if pid > 0:
                sys.exit(0)
        except OSError as e:
            self.logger.error(f"Fork #1 failed: {e}")
            sys.exit(1)
        
        os.chdir('/')
        os.setsid()
        os.umask(0)
        
        try:
            pid = os.fork()
            if pid > 0:
                sys.exit(0)
        except OSError as e:
            self.logger.error(f"Fork #2 failed: {e}")
            sys.exit(1)
        
        sys.stdout.flush()
        sys.stderr.flush()
        
        with open('/dev/null', 'r') as dev_null:
            os.dup2(dev_null.fileno(), sys.stdin.fileno())
        with open(self.log_file, 'a') as log_file:
            os.dup2(log_file.fileno(), sys.stdout.fileno())
            os.dup2(log_file.fileno(), sys.stderr.fileno())
    
    def _write_pid_file(self):
        try:
            with open(self.pid_file, 'w') as f:
                f.write(str(os.getpid()))
        except IOError as e:
            self.logger.warning(f"Failed to write PID file: {e}")
    
    def _remove_pid_file(self):
        try:
            if os.path.exists(self.pid_file):
                os.remove(self.pid_file)
        except IOError as e:
            self.logger.warning(f"Failed to remove PID file: {e}")

def main():
    parser = argparse.ArgumentParser(
        description='Zombie Process Reaper - Find and eliminate zombie processes'
    )
    parser.add_argument(
        '-d', '--daemon',
        action='store_true',
        help='Run as daemon in background'
    )
    parser.add_argument(
        '-i', '--interval',
        type=int,
        default=60,
        help='Scan interval in seconds (default: 60)'
    )
    parser.add_argument(
        '-l', '--log',
        type=str,
        default=LOG_FILE,
        help=f'Log file path (default: {LOG_FILE})'
    )
    parser.add_argument(
        '-p', '--pid-file',
        type=str,
        default=PID_FILE,
        help=f'PID file path for daemon (default: {PID_FILE})'
    )
    parser.add_argument(
        '-1', '--once',
        action='store_true',
        help='Run only one scan and exit'
    )
    
    args = parser.parse_args()
    
    reaper = ZombieReaper(
        log_file=args.log,
        pid_file=args.pid_file,
        daemon=args.daemon
    )
    
    if args.once:
        reaper.scan_once()
    else:
        reaper.run_daemon(interval=args.interval)

if __name__ == '__main__':
    main()
