#!/bin/sh

set -eu

if [ "${FUNNY_JOKES_WAIT_FOR_CREDENTIALS:-0}" = "1" ]; then
  credential_path="${AWS_SHARED_CREDENTIALS_FILE:-/run/funny-jokes-aws/credentials}"
  attempts=0

  while [ ! -r "$credential_path" ] || [ ! -s "$credential_path" ]; do
    attempts=$((attempts + 1))
    if [ "$attempts" -ge 300 ]; then
      printf 'Credential handoff timed out.\n' >&2
      exit 1
    fi
    sleep 0.1
  done
fi

exec "$@"
