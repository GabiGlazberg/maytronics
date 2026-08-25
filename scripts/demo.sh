#!/usr/bin/env bash

set -Eeuo pipefail
set +x

readonly SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
readonly PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
readonly TERRAFORM_DIR="$PROJECT_ROOT/terraform"
readonly IMAGE_NAME="funny-jokes:local"
readonly CONTAINER_NAME="funny-jokes-demo"

for required_command in terraform docker; do
  command -v "$required_command" >/dev/null 2>&1 || {
    printf 'Error: %s is required.\n' "$required_command" >&2
    exit 1
  }
done

: "${AWS_ACCESS_KEY_ID:?Set AWS_ACCESS_KEY_ID before running this script.}"
: "${AWS_SECRET_ACCESS_KEY:?Set AWS_SECRET_ACCESS_KEY before running this script.}"

export AWS_REGION="eu-north-1"
export AWS_DEFAULT_REGION="eu-north-1"
export AWS_EC2_METADATA_DISABLED="true"

terraform -chdir="$TERRAFORM_DIR" init -input=false
terraform -chdir="$TERRAFORM_DIR" apply -input=false -auto-approve

docker build --tag "$IMAGE_NAME" "$PROJECT_ROOT"

printf 'Starting the API at http://127.0.0.1:8000/docs\n'
printf 'Press Ctrl+C to stop and remove the container.\n'

exec docker run --rm \
  --name "$CONTAINER_NAME" \
  --publish 8000:8000 \
  --env AWS_ACCESS_KEY_ID \
  --env AWS_SECRET_ACCESS_KEY \
  --env AWS_SESSION_TOKEN \
  --env AWS_REGION \
  --env AWS_DEFAULT_REGION \
  --env AWS_EC2_METADATA_DISABLED \
  "$IMAGE_NAME"
