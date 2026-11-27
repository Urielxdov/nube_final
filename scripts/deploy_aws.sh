#!/usr/bin/env bash
set -euo pipefail
: "${AWS_REGION:?}" "${ECS_CLUSTER:?}" "${ECS_SERVICE:?}" "${GITHUB_SHA:?}" "${PRIVATE_SUBNETS:?}"   "${APP_SECURITY_GROUP:?}" "${MIGRATION_DB_SECRET_ARN:?}" "${WEB_BUCKET:?}" "${CLOUDFRONT_ID:?}" "${BASE_URL:?}"
[[ "$GITHUB_SHA" =~ ^[0-9a-f]{40}$ ]]
[[ "$BASE_URL" =~ ^https://[a-zA-Z0-9.-]+$ ]]
account=$(aws sts get-caller-identity --query Account --output text)
repository="$account.dkr.ecr.$AWS_REGION.amazonaws.com"
image="$repository/tecno-api:$GITHUB_SHA"
if ! aws ecr describe-images --repository-name tecno-api --image-ids "imageTag=$GITHUB_SHA" >/dev/null 2>&1; then
  aws ecr get-login-password | docker login --username AWS --password-stdin "$repository"
  docker build --platform linux/amd64 -f backend/Dockerfile -t "$image" .
  docker push "$image"
fi

working=$(mktemp -d)
trap 'rm -f "$working/definition.json" "$working/migration.json" "$working/task.json" "$working/run.json" "$working/index-before.html"; rmdir "$working"' EXIT
previous=$(aws ecs describe-services --cluster "$ECS_CLUSTER" --services "$ECS_SERVICE"   --query 'services[0].taskDefinition' --output text)
[[ "$previous" == arn:* ]]
echo "Definición anterior para recuperación: $previous"
old_index=$(aws s3api head-object --bucket "$WEB_BUCKET" --key index.html --query VersionId --output text 2>/dev/null || true)
if [[ -n "$old_index" && "$old_index" != "None" ]]; then
  echo "Versión anterior de index.html: $old_index"
fi

aws ecs describe-task-definition --task-definition "$previous" --query taskDefinition |
  jq --arg image "$image" 'del(.registeredAt,.registeredBy,.status,.taskDefinitionArn,.revision,.requiresAttributes,.compatibilities) |
    (.containerDefinitions[] | select(.name=="api") | .image) = $image' > "$working/definition.json"
jq --arg secret "$MIGRATION_DB_SECRET_ARN" '.family="tecno-migracion" |
  (.containerDefinitions[] | select(.name=="api") | .secrets[] | select(.name=="DB_CREDENTIALS") | .valueFrom)=$secret'   "$working/definition.json" > "$working/migration.json"
aws ecs register-task-definition --cli-input-json "file://$working/migration.json" > "$working/task.json"
migration=$(jq -er '.taskDefinition.taskDefinitionArn' "$working/task.json")
network=$(jq -cn --arg subnets "$PRIVATE_SUBNETS" --arg sg "$APP_SECURITY_GROUP"   '{awsvpcConfiguration:{subnets:($subnets|split(",")),securityGroups:[$sg],assignPublicIp:"DISABLED"}}')
aws ecs run-task --cluster "$ECS_CLUSTER" --task-definition "$migration" --launch-type FARGATE --platform-version 1.4.0   --network-configuration "$network"   --overrides '{"containerOverrides":[{"name":"api","command":["alembic","upgrade","head"]}]}' > "$working/run.json"
task=$(jq -er '.tasks[0].taskArn' "$working/run.json")
aws ecs wait tasks-stopped --cluster "$ECS_CLUSTER" --tasks "$task"
exit_code=$(aws ecs describe-tasks --cluster "$ECS_CLUSTER" --tasks "$task"   --query 'tasks[0].containers[?name==`api`].exitCode | [0]' --output text)
if [[ "$exit_code" != 0 ]]; then
  echo "Migración fallida. Revisa CloudWatch y el motivo de la tarea $task." >&2
  exit 1
fi

revision=$(aws ecs register-task-definition --cli-input-json "file://$working/definition.json"   --query taskDefinition.taskDefinitionArn --output text)
aws ecs update-service --cluster "$ECS_CLUSTER" --service "$ECS_SERVICE" --task-definition "$revision" >/dev/null
aws ecs wait services-stable --cluster "$ECS_CLUSTER" --services "$ECS_SERVICE"
active=$(aws ecs describe-services --cluster "$ECS_CLUSTER" --services "$ECS_SERVICE"   --query 'services[0].taskDefinition' --output text)
[[ "$active" == "$revision" ]]
curl --fail --silent --show-error "$BASE_URL/api/health" >/dev/null
aws s3 sync frontend/dist/ "s3://$WEB_BUCKET/" --exclude index.html --only-show-errors
aws s3 cp frontend/dist/index.html "s3://$WEB_BUCKET/index.html"   --cache-control 'no-cache' --content-type 'text/html; charset=utf-8' --only-show-errors
invalidation=$(aws cloudfront create-invalidation --distribution-id "$CLOUDFRONT_ID" --paths '/*'   --query Invalidation.Id --output text)
aws cloudfront wait invalidation-completed --distribution-id "$CLOUDFRONT_ID" --id "$invalidation"
python scripts/smoke.py --url "$BASE_URL"
