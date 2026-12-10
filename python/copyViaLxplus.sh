#!/bin/bash
# Copy files from the Swierk SE (T1_PL_NCBJ_Disk) to this host, using lxplus as a relay.
#
# Why: the Swierk xrootd redirector (se.cis.gov.pl) is IPv4, but it redirects to pool nodes
# (sgate*.cis.gov.pl) that have only IPv6 addresses. The 10.15.0.0/16 network has no IPv6,
# so these files fail here with "Redirect limit has been reached".
# lxplus has IPv6, so each file is read there with "xrdcp ... -" and streamed back over ssh.
# Nothing is stored on lxplus (except the grid proxy copy, removed at exit).
#
# Run on THIS host (not on lxplus), outside the container; it needs only ssh.
# You are asked for the lxplus password/Kerberos once: one ssh master connection is reused.
# Remote commands must work in tcsh (lxplus login shell): use "env VAR=value cmd", no "2>" redirections.
#
# Usage:
#   ./copyViaLxplus.sh <listWithSizes> <localBaseDir> [remoteBasePath] [nParallel]
# <listWithSizes>: lines "<remote path> <size in bytes>", e.g. from
#   xrdfs root://se.cis.gov.pl:1094 ls -l <dir> | awk '{print $NF, $(NF-1)}'
# Example (output of 20_1_0_p4_27_11_2026_v2 missing locally):
#   cd /scratch_hdd/akalinow/CMS/OMTF/PhaseII/analysis_DataDump_20_1_0_pre4
#   <path to>/PrivateMCProduction/python/copyViaLxplus.sh 20_1_0_p4_27_11_2026_v2.missing.sizes 20_1_0_p4_27_11_2026_v2
#
# Needs a valid local grid proxy (voms-proxy-init -voms cms), it is copied to lxplus.

set -u
LIST=${1:?list file with "<remote path> <size>" lines}
LOCAL=${2:?local base directory}
REMOTE_BASE=${3:-/grid/cms/store/user/akalinow/Data/Analysis/$(basename "$LOCAL")}
NPAR=${4:-4}
REDIRECTOR=root://se.cis.gov.pl:1094
RELAY=lxplus

# Ask for the password in the terminal: the desktop session sets SSH_ASKPASS=/usr/bin/ksshaskpass,
# which does not exist in the container ("ssh_askpass: exec(...): No such file or directory").
unset SSH_ASKPASS SSH_ASKPASS_REQUIRE
[ -t 0 ] || { echo "Run from an interactive terminal (needed for the lxplus password prompt)"; exit 1; }

PROXY=${X509_USER_PROXY:-/tmp/x509up_u$(id -u)}
[ -s "$PROXY" ] || { echo "No grid proxy at $PROXY, run voms-proxy-init -voms cms"; exit 1; }

SOCK=$(mktemp -u /tmp/lxplus_relay_XXXXXX)
REMOTE_PROXY=/tmp/x509up_relay_$(basename "$SOCK")

cleanup() {
  ssh -S "$SOCK" "$RELAY" "rm -f $REMOTE_PROXY" 2>/dev/null
  ssh -S "$SOCK" -O exit "$RELAY" 2>/dev/null
}
trap cleanup EXIT

# One master connection: a single login, and all copies run on the same lxplus node.
ssh -M -S "$SOCK" -o ControlPersist=yes -o ServerAliveInterval=60 -fN "$RELAY" || { echo "ssh to $RELAY failed"; exit 1; }
ssh -S "$SOCK" "$RELAY" "umask 077; cat > $REMOTE_PROXY" < "$PROXY" || { echo "proxy copy failed"; exit 1; }
echo "relay node: $(ssh -n -S "$SOCK" "$RELAY" hostname)"
ssh -n -S "$SOCK" "$RELAY" "env X509_USER_PROXY=$REMOTE_PROXY voms-proxy-info -timeleft" | sed "s/^/proxy seconds left on relay: /"

copyOne() {
  local f=$1 size=${2%:}   # tolerate "<size>:" from old missing.sizes lists
  local out=$LOCAL/${f#$REMOTE_BASE/}
  if [ -f "$out" ] && [ "$(stat -c %s "$out")" = "$size" ]; then echo "SKIP $out"; return 0; fi
  mkdir -p "$(dirname "$out")"
  ssh -n -S "$SOCK" "$RELAY" "env X509_USER_PROXY=$REMOTE_PROXY xrdcp -s -f $REDIRECTOR/$f -" > "$out.part" 2> "$out.err"
  local got=$(stat -c %s "$out.part")
  if [ "$got" = "$size" ]; then
    mv "$out.part" "$out"; rm -f "$out.err"; echo "OK   $out"
  else
    echo "FAIL $f (got $got of $size bytes): $(tail -1 "$out.err")"; rm -f "$out.part" "$out.err"
  fi
}
export -f copyOne
export SOCK RELAY REMOTE_PROXY REDIRECTOR LOCAL REMOTE_BASE

echo "files to copy: $(wc -l < "$LIST"), $(awk '{s+=$2} END {printf "%.2f GB", s/1e9}' "$LIST")"
LOG=$LOCAL.relay.log
xargs -a "$LIST" -P "$NPAR" -n 2 bash -c 'copyOne "$0" "$1"' | tee "$LOG"
echo "OK: $(grep -c '^OK' "$LOG")  SKIP: $(grep -c '^SKIP' "$LOG")  FAIL: $(grep -c '^FAIL' "$LOG")  (log: $LOG)"
