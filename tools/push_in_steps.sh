#!/bin/zsh
# Push the commits GitHub does not have yet, one commit per push, retrying each until it goes through.
# A dropped connection then costs one small upload, not the whole lot. Safe to run again at any time.
#
#   tools/push_in_steps.sh [remote branch, default main] [second remote branch to keep identical, optional]
#
# Uses port 443, because port 22 is often blocked on the project's network. Set OSCC_SSH_KEY to the private
# key that may push to the repository; without it ssh's usual keys are tried.
cd "$(dirname "$0")/.." || exit 1
BR=${1:-main}
ALSO=$2
REMOTE=ssh://git@ssh.github.com:443/ORION2809/OSCC.git
KEY=${OSCC_SSH_KEY:+-i $OSCC_SSH_KEY -o IdentitiesOnly=yes}
export GIT_SSH_COMMAND="ssh ${KEY} -o BatchMode=yes -o ConnectTimeout=30 -o ServerAliveInterval=10 -o ServerAliveCountMax=6"
for attempt in {1..10}; do git fetch -q $REMOTE "+refs/heads/${BR}:refs/remotes/origin/${BR}" 2>/dev/null && break; sleep 10; done
if ! git merge-base --is-ancestor "origin/${BR}" HEAD; then echo "GitHub ${BR} is not an ancestor of this branch: not pushing"; exit 3; fi
commits=($(git rev-list --reverse "origin/${BR}..HEAD"))
echo "$(date +%T) ${#commits} commits to push to ${BR}"
n=0
for c in $commits; do
  (( n++ ))
  for attempt in {1..40}; do
    t0=$(date +%s)
    if git push -q $REMOTE "${c}:refs/heads/${BR}" 2>/dev/null; then
      git update-ref "refs/remotes/origin/${BR}" $c
      echo "$(date +%T) pushed $n/${#commits} $(git log -1 --format='%h %s' $c | cut -c1-70) ($(( $(date +%s) - t0 )) s)"
      continue 2
    fi
    sleep $(( attempt < 6 ? 10 : 30 ))
  done
  echo "$(date +%T) GAVE UP on $(git log -1 --format='%h %s' $c)"; exit 2
done
if [[ -n "$ALSO" ]]; then
  for attempt in {1..20}; do
    git push -q $REMOTE "HEAD:refs/heads/${ALSO}" 2>/dev/null && { git update-ref "refs/remotes/origin/${ALSO}" HEAD; echo "$(date +%T) ${ALSO} set to the same commit"; break; }
    sleep 15
  done
fi
echo "$(date +%T) ALL PUSHED: GitHub ${BR} is at $(git rev-parse --short "origin/${BR}")"
