#!/usr/bin/env bash
set -euo pipefail
: "${ECR_REPOSITORY_URI:?CodeBuild must set ECR_REPOSITORY_URI}"
: "${CODEBUILD_RESOLVED_SOURCE_VERSION:?CodeBuild source commit is missing}"
: "${EXECUTION_ROLE_ARN:?ECS task execution role is missing}"
: "${APP_LOG_GROUP_NAME:?CloudWatch log group name is missing}"
: "${AWS_DEFAULT_REGION:?AWS region is missing}"
export RELEASE_VERSION="${CODEBUILD_RESOLVED_SOURCE_VERSION:0:12}"
export IMAGE_URI="$ECR_REPOSITORY_URI:$RELEASE_VERSION"
registry="${ECR_REPOSITORY_URI%%/*}"
echo "Building $IMAGE_URI"
aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$registry"
docker build --build-arg "APP_VERSION=$RELEASE_VERSION" -t "$IMAGE_URI" .
docker push "$IMAGE_URI"
python3 infra/render_deploy.py
