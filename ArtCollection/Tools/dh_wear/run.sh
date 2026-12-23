#!/bin/sh
# dh_wear/run.sh <script> <args>   the headless Blender runner, from Git Bash
cd "$(dirname "$0")/.." && powershell -NoProfile -ExecutionPolicy Bypass -File run.ps1 "dh_wear\\$1" "$2"
