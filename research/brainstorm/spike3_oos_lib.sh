#!/bin/bash
# SPIKE3-DATA shared helpers (docs/prompts/SPIKE3_DATA_NOTE.md section 5): every S3 write of the run goes through put_new or cp_new, so no existing
# key is ever overwritten. Needs $A (aws binary). Sourced by spike3_oos_east.sh and spike3_oos_tokyo.sh.
#   key_absent s3://bucket/key   rc 0 when the key does not exist (head-object 404); rc 1 when it exists; any other error stops the run (exit 3)
#   put_new <local_file> s3://bucket/key        upload only if the key is absent
#   cp_new s3://src_key s3://bucket/key          server-side copy only if the key is absent
#   prefix_empty s3://bucket/prefix/              stops the run unless the prefix holds no object
key_absent() {
  local u=${1#s3://} out rc=0
  out=$($A s3api head-object --bucket "${u%%/*}" --key "${u#*/}" --region ap-northeast-1 2>&1) || rc=$?
  [ $rc = 0 ] && return 1
  echo "$out" | grep -qE "Not Found|404" && return 0
  echo "[GUARD] head-object error on $1 (rc $rc): $out"; exit 3
}
put_new() { key_absent "$2" || { echo "[GUARD] EXISTS, not written: $2"; exit 3; }; $A s3 cp --only-show-errors "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] upload failed: $2"; exit 3; }; }
cp_new() { key_absent "$2" || { echo "[GUARD] EXISTS, not written: $2"; exit 3; }; $A s3 cp --only-show-errors "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] copy failed: $1 -> $2"; exit 3; }; }
prefix_empty() { local rc=0 out n; out=$($A s3 ls "$1" --recursive --region ap-northeast-1) || rc=$?      # rc 1 = nothing listed (checker 2026-12-18)
  [ $rc = 0 ] || [ $rc = 1 ] || { echo "[GUARD] list failed rc $rc: $1"; exit 3; }
  n=$(printf "%s" "$out" | grep -c . || true)
  [ "$n" = 0 ] || { echo "[GUARD] prefix not empty ($n objects): $1"; exit 3; }; }
put_dir_new() { local f; for f in "$1"/*; do [ -f "$f" ] && put_new "$f" "$2/$(basename "$f")"; done; }   # every file of a local folder, each guarded
# ---- resume (user 2026-12-18: on spot, a replacement machine continues where the last one stopped). Needs $R = this run's own prefix.
#   is_done <stage>      rc 0 when $R/stages/<stage>.done exists
#   mark <stage>         writes $R/stages/<stage>.done (guarded: a stage is marked once)
#   put_own <local> <key> / put_own_dir <dir> <prefix>   upload into this run's OWN prefix only (a later attempt may rewrite its own keys);
#                        refuses any key outside $R
#   cp_same_or_new <src> <dst>   shared prefixes: copy when dst is absent; when dst exists with the same size as src (an earlier attempt of this
#                        run copied it), skip; any other existing dst stops the run (never overwritten)
is_done() { ! key_absent $R/stages/$1.done; }
mark() { local t; t=$(mktemp); date -u > $t; put_new $t $R/stages/$1.done; rm -f $t; echo "[STAGE] $1 done $(date -u)"; }
own() { case "$1" in "$R"/*) ;; *) echo "[GUARD] not in the run's own prefix: $1"; exit 3;; esac; }
put_own() { own "$2"; $A s3 cp --only-show-errors "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] upload failed: $2"; exit 3; }; }
put_own_dir() { own "$2"; $A s3 cp --only-show-errors --recursive "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] upload failed: $2"; exit 3; }; }
get_own_dir() { own "$1"; mkdir -p "$2"; $A s3 cp --only-show-errors --recursive "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] download failed: $1"; exit 3; }; }
size_of() { local u=${1#s3://}; $A s3api head-object --bucket "${u%%/*}" --key "${u#*/}" --region ap-northeast-1 --query ContentLength --output text; }
# CPX (env, optional): extra s3 cp flags. east sets --copy-props none: aws-cli v2 reads the source's tags for a multipart S3-to-S3 copy
# (objects > 8 MB), which the hl-build2-ec2 role may not do (s3:GetObjectTagging, AccessDenied 2026-12-18). Tags are not used here.
cp_same_or_new() {
  if key_absent "$2"; then $A s3 cp --only-show-errors ${CPX:-} "$1" "$2" --region ap-northeast-1 || { echo "[GUARD] copy failed: $1 -> $2"; exit 3; }; return 0; fi
  local a b; a=$(size_of "$1") || exit 3; b=$(size_of "$2") || exit 3
  [ "$a" = "$b" ] && { echo "[GUARD] already copied (same size $a): $2"; return 0; }
  echo "[GUARD] EXISTS with a different size ($b vs $a), not written: $2"; exit 3; }
