#!/bin/bash

set -e

HOST="101.43.65.175"
PASSWORD='$|8.N56aRcmK*'
USER="root"
WORK_DIR="/root/zombie_test"
SSHPASS="/opt/homebrew/bin/sshpass"

echo "=== Step 1: Creating working directory on remote server ==="
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "mkdir -p $WORK_DIR"

echo "=== Step 2: Copying files to remote server ==="
$SSHPASS -p "$PASSWORD" scp -o StrictHostKeyChecking=no zombie_reaper.py zombie_generator.c $USER@$HOST:$WORK_DIR/

echo "=== Step 3: Compiling zombie generator on remote server ==="
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "cd $WORK_DIR && gcc -o zombie_generator zombie_generator.c"

echo "=== Step 4: Checking initial zombie processes ==="
echo "--- Initial zombie count ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'"

echo "=== Step 5: Starting zombie generator in background ==="
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "cd $WORK_DIR && nohup ./zombie_generator > zombie_output.log 2>&1 &"

echo "=== Step 6: Waiting 3 seconds for zombie to appear ==="
sleep 3

echo "=== Step 7: Checking zombie processes after generator started ==="
echo "--- Zombie count after starting generator ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'"

echo "=== Step 8: Running zombie reaper once ==="
echo "--- Reaper output ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "cd $WORK_DIR && python3 zombie_reaper.py --once --log zombie_reaper.log 2>&1"

echo "=== Step 9: Waiting 2 seconds for processes to be reaped ==="
sleep 2

echo "=== Step 10: Checking zombie processes after reaper ran ==="
echo "--- Zombie count after reaper ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "ps aux | grep 'Z' | grep -v grep || echo 'No zombie processes found'"

echo "=== Step 11: Checking reaper log file ==="
echo "--- Reaper log content ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "cd $WORK_DIR && cat zombie_reaper.log 2>/dev/null || echo 'Log file not found'"

echo "=== Step 12: Checking generator output ==="
echo "--- Generator output ---"
$SSHPASS -p "$PASSWORD" ssh -o StrictHostKeyChecking=no $USER@$HOST "cd $WORK_DIR && cat zombie_output.log 2>/dev/null || echo 'Generator output not found'"

echo "=== Test completed ==="
