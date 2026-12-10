#!/bin/bash
# Copy the CRAB output of a task tag from the Swierk SE (T1_PL_NCBJ_Disk) directly with xrdcp.
# Only files missing locally (or with a different size) are copied, so it can be rerun after resubmissions.
# If a file fails with "Redirect limit has been reached" (IPv6-only pool node), use copyViaLxplus.sh with
# the <tag>.missing.sizes list written at the end.
#
# Run inside the container after cmsenv (needs xrdfs/xrdcp and a grid proxy):
#   cd analysis_DataDump_<release>
#   <path to>/PrivateMCProduction/python/copyFromNCBJ.sh <tag> [nParallel]
# Remote: /store/user/akalinow/Data/Analysis/<tag> (CRAB analysis output, 4 directory levels below <tag>).
# Local layout: ./<tag>/<dataset>/<dataset>/<YYMMDD_HHMMSS>/0000/{data_dump,omtfTree}_<job>.root
set -u
TAG=${1:?task tag, e.g. 20_1_0_p4_07_12_2026_v1}
NPAR=${2:-4}
SE=root://se.cis.gov.pl:1094
BASE=/grid/cms/store/user/akalinow/Data/Analysis/$TAG
LIST=$TAG.list.sizes

#list "<remote path> <size>" of all root files (layout <dataset>/<dataset>/<time>/<NNNN>/)
: > $LIST
for d in $(xrdfs $SE ls $BASE); do
  for p in $(xrdfs $SE ls $d); do
    for t in $(xrdfs $SE ls $p); do
      for n in $(xrdfs $SE ls $t); do
        xrdfs $SE ls -l $n | awk '$NF ~ /\.root$/ {print $NF, $(NF-1)}' >> $LIST
      done
    done
  done
done
echo "files on the SE: $(wc -l < $LIST), $(awk '{s+=$2} END {printf "%.2f GB", s/1e9}' $LIST)"

copyOne() {
  local f=$1 size=$2
  local out=$TAG/${f#$BASE/}
  if [ -f "$out" ] && [ "$(stat -c %s "$out")" = "$size" ]; then echo "SKIP $out"; return 0; fi
  mkdir -p "$(dirname "$out")"
  if xrdcp -s -f "$SE/$f" "$out.part" 2> "$out.err" && [ "$(stat -c %s "$out.part")" = "$size" ]; then
    mv "$out.part" "$out"; rm -f "$out.err"; echo "OK   $out"
  else
    echo "FAIL $f $size: $(tail -1 "$out.err")"; rm -f "$out.part" "$out.err"
  fi
}
export -f copyOne
export SE BASE TAG

LOG=$TAG.copy.log
xargs -a $LIST -P $NPAR -n 2 bash -c 'copyOne "$0" "$1"' > $LOG
grep '^FAIL' $LOG | awk '{sub(/:$/, "", $3); print $2, $3}' > $TAG.missing.sizes
echo "OK: $(grep -c '^OK' $LOG)  SKIP: $(grep -c '^SKIP' $LOG)  FAIL: $(grep -c '^FAIL' $LOG)  (log: $LOG, failed: $TAG.missing.sizes)"
