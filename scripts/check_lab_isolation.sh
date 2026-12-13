#!/usr/bin/env bash
# Run only on a fresh hosted runner. All Compose cleanup belongs to the lab scripts.
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || {
  echo 'Run in the Backend external labs workflow on a disposable runner.' >&2
  exit 1
}
case "${1:-}" in
  scripts/test_queue_brokers.sh|scripts/test_architecture_lab.sh) ;;
  *) exit 2 ;;
esac
lab_script=$1
lab_state=$(mktemp -d)
export lab_script lab_state

# Both labs have four long-running services. Pause the outer script just before
# its client starts, so two complete runs overlap it without relying on sleeps.
probe_lab() {
  local project=$3 before after
  local format='{{.Id}} {{.State.StartedAt}} {{.State.Running}}'
  local -a compose=(command docker "$@") ids marker
  [[ $project =~ ^pythoria-[a-z]+-[0-9a-f]{32}$ && $project != "$COMPOSE_PROJECT_NAME" ]]
  [[ $PYTHORIA_TEST_IMAGE == "$project:test" ]]
  mapfile -t ids < <("${compose[@]}" ps -q)
  [[ ${#ids[@]} == 4 ]]
  before=$(command docker inspect -f "$format" "${ids[@]}")
  printf '%s\n' "$project" >> "$lab_state/projects"
  printf '%s\n' "${ids[@]}" >> "$lab_state/ids"
  printf 'Checking %s\n%s\n' "$project" "$before"

  # The same key/table must be absent at the start of each run.
  if [[ $lab_script == scripts/test_queue_brokers.sh ]]; then
    local -a redis=("${compose[@]}" exec -T redis redis-cli --no-auth-warning -a synthetic-local-only -n 15 --raw)
    [[ $("${redis[@]}" SET lab_marker "$project" NX) == OK ]]
    marker=("${redis[@]}" GET lab_marker)
  else
    local -a sql=("${compose[@]}" exec -T db psql -U postgres -d postgres -qAt -v ON_ERROR_STOP=1 -c)
    "${sql[@]}" "CREATE TABLE lab_marker (owner text); INSERT INTO lab_marker VALUES ('$project')"
    marker=("${sql[@]}" 'SELECT owner FROM lab_marker')
  fi

  if [[ $lab_role == outer ]]; then
    for _ in 1 2; do
      # Inheriting the outer name must never grant the inner run ownership.
      lab_role=inner COMPOSE_PROJECT_NAME="$project" "$lab_script"
      after=$(command docker inspect -f "$format" "${ids[@]}")
      [[ $after == "$before" && $("${marker[@]}") == "$project" ]]
    done
  fi
}
# Intercept only the Bash call to "compose -p NAME -f FILE run". Forward
# every command to Docker, including the original client and exit trap.
docker() {
  if [[ $1 == compose && ${6:-} == run ]]; then
    probe_lab "${@:1:5}"
  fi
  command docker "$@"
}
export -f docker probe_lab
lab_role=outer COMPOSE_PROJECT_NAME="pythoria-probe-$(python3 -c 'from uuid import uuid4; print(uuid4().hex)')" "$@"

[[ $(sort -u "$lab_state/projects" | wc -l) == 3 ]]
[[ $(sort -u "$lab_state/ids" | wc -l) == 12 ]]
while read -r project; do
  remaining=$(command docker ps -aq --filter "label=com.docker.compose.project=$project")
  [[ -z $remaining ]]
done < "$lab_state/projects"
echo 'Verified three distinct projects, twelve fresh service containers and isolated data.'
