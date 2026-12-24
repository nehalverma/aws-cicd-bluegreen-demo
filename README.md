# Demo 3 — Forma & Found · Container CI/CD with Blue/Green Deployment

A polished, responsive, *fictional* home-decor storefront built for a classroom demonstration of AWS CI/CD. This is a **completely separate project** for GitHub repository [`nehalverma/aws-cicd-bluegreen-demo`](https://github.com/nehalverma/aws-cicd-bluegreen-demo). It does **not** modify the previous `aws-cicd-training-demo` project.

## What students see

- Beautiful editorial hero image and six original product photos (shipped with the repo; no remote image dependency).
- A responsive home page, collection filters, product prices, and an interactive shopping bag that persists in browser storage.
- A build/version indicator in the hero and footer to compare releases during deployments.
- A healthy `GET /healthz` endpoint used by the application load balancer, and a controlled failure switch for a rollback lesson.
- A newsletter form and checkout **UI-only**; no email, payments, user accounts, or purchase transactions.

## Architecture

```text
GitHub (main)
  | source via AWS CodeConnections
  v
CodePipeline Source -> CodeBuild (unittest -> Docker build -> ECR push)
                                          |
                                          v
                         taskdef.json + appspec.yaml + imageDetail.json
                                          |
                                          v
                     CodePipeline CodeDeployToECS -> CodeDeploy
                                          |
                                          v
               ECS Fargate blue/green service + application load balancer
               :80 production listener    :9000 test listener
                        \                  /
                         two target groups
```

Infrastructure files:

- `infra/00-ecr.yaml`: creates ECR repository first, separately from ECS deployment.
- `infra/10-bluegreen-pipeline.yaml`: creates a VPC, public subnets, ALB, target groups, ECS/Fargate, IAM, CodeDeploy, CodeBuild, S3 artifacts, and CodePipeline.
- `infra/taskdef.template.json`: the Fargate task definition used for each release. Build creates `taskdef.json` with `<IMAGE1_NAME>` for CodePipeline image substitution.
- `infra/appspec.template.yaml`: CodeDeploy ECS AppSpec showing container name, port, and `<TASK_DEFINITION>` placeholder.
- `buildspec.yml`: automated test, image build/push, and release artifact generation.
- `demo-settings.json`: set `fail_health` to `true` to demonstrate unsuccessful green deployment.

## Preview locally — no AWS needed

Requires Python 3.10+ (the provided Docker image uses 3.12). No packages to install.

```sh
python3 server.py
```

Open `http://localhost:8080` in a browser. Run checks:

```sh
python3 -m unittest discover -s tests -v
```

Optional container preview:

```sh
docker build -t forma-found:local .
docker run --rm -p 8080:8080 -e APP_VERSION=v1 forma-found:local
```

Local healthy and failing API test:

```sh
curl -i http://localhost:8080/healthz          # 200
DEMO_FAIL_HEALTH=1 PORT=8081 python3 server.py  # separate terminal
curl -i http://localhost:8081/healthz          # 503
```

## CloudFormation deployment in N. Virginia (`us-east-1`)

**Prerequisites:** AWS CLI v2 and Docker installed and signed in to your AWS account; permissions for CloudFormation, IAM, VPC, ALB, ECS, ECR, CodeBuild, CodePipeline, CodeDeploy, S3, and CodeConnections. AWS credentials and a GitHub connection already authorized to `nehalverma/aws-cicd-bluegreen-demo` must be available. You cannot reuse an existing connection unless it can read the new repository; update the GitHub app grant if needed. The example CLI commands below assume Linux/macOS or a compatible shell. For the first build in a fresh repo, commit all files before creating the pipeline. CloudFormation template uses `CAPABILITY_IAM` to create IAM roles.

**1. Push this complete project into the new GitHub repo** on `main` (not the older demo). From an empty local folder containing these extracted project files:

```sh
git init
git branch -M main
git add .
git commit -m "Initial Demo 3 Forma & Found storefront"
git remote add origin https://github.com/nehalverma/aws-cicd-bluegreen-demo.git
git push -u origin main
```

If your new repository already includes a README/initial commit, clone it first, copy the project files into the clone, and commit/push there to avoid unrelated-history errors. **Do not commit the ZIP file**, only its extracted contents.

**2. Create ECR bootstrap stack**. Set your account's region:

```sh
export AWS_DEFAULT_REGION=us-east-1
aws cloudformation deploy \
  --stack-name demo3-forma-ecr \
  --template-file infra/00-ecr.yaml \
  --region us-east-1
export ECR_REPOSITORY_URI=$(aws cloudformation describe-stacks \
  --stack-name demo3-forma-ecr --region us-east-1 \
  --query 'Stacks[0].Outputs[?OutputKey==`RepositoryUri`].OutputValue' --output text)
echo "$ECR_REPOSITORY_URI"
```

**3. Push the first Docker image** before deploying ECS, so its initial task can start. These commands assume Docker and AWS CLI installed:

```sh
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin "${ECR_REPOSITORY_URI%/*}"
docker build --build-arg APP_VERSION=v1 -t "$ECR_REPOSITORY_URI:v1" .
docker push "$ECR_REPOSITORY_URI:v1"
```

**4. Create or verify an AWS CodeConnections GitHub connection** in AWS Developer Tools → Connections in `us-east-1`. Verify state **Available** and that it has access to the new repo. Copy its ARN, then deploy:

```sh
export GITHUB_CONNECTION_ARN='arn:aws:codeconnections:us-east-1:YOUR_ACCOUNT:connection/YOUR_ID'
aws cloudformation deploy \
  --stack-name demo3-forma-platform \
  --template-file infra/10-bluegreen-pipeline.yaml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
    GitHubConnectionArn="$GITHUB_CONNECTION_ARN" \
    GitHubRepository=nehalverma/aws-cicd-bluegreen-demo \
    GitHubBranch=main \
    EcrRepositoryUri="$ECR_REPOSITORY_URI" \
    InitialImageUri="$ECR_REPOSITORY_URI:v1" \
    TestListenerCidr="YOUR_PUBLIC_IP/32" \
  --region us-east-1
```

**For a quick demo**, the `TestListenerCidr` default is `0.0.0.0/0` (exposes the preview site to the internet). Prefer your actual public IPv4 `/32`. The production listener uses unencrypted **HTTP port 80** for this training example; add an ACM certificate and HTTPS before real-world use. The Fargate tasks are in public subnets with public IPs for simple ECR/log access but their inbound security group only allows the load balancer. This is a *training-only* network design, not a production hardened setup.

Find the website address in the `demo3-forma-platform` CloudFormation **Outputs** (`WebsiteUrl`); the staging preview URL is `PreviewUrl`. Initial site might take a few minutes while ECS starts and ALB reports health. CloudFormation has not been deployed by this kit — deploying resources requires your AWS account.

**5. Watch the pipeline.** The template's GitHub source action automatically detects commits on `main`. In AWS CodePipeline find `demo3-forma-platform-pipeline`. The image tag is the first 12 characters of the Git commit SHA. CodeBuild's `buildspec.yml` runs automated unit tests, builds/pushes the Docker image to ECR, writes release artifacts and passes them to `CodeDeployToECS`. CodeDeploy creates a new Fargate task set, registers it in the second target group, and switches the production listener after the deployment validates. Deployment config is `CodeDeployDefault.ECSAllAtOnce`; the old task set is retained for 5 minutes after success. The preview target group on port 9000 lets you inspect green before traffic moves, but with all-at-once traffic switching the inspection window is brief. No manual approval stage is included in this template.

## Live classroom runbook (20–30 minutes)

1. **v1 baseline:** Open production URL. Show the polished storefront, product cards, cart, and the `BUILD · V1` release indicator. In AWS show ECS, ALB 2 target groups, and the baseline CodeDeploy deployment group.
2. **v2 success:** Change a visible headline in `index.html` (e.g., `Space to feel at home.` to `Made for slow mornings.`), commit to `main`, then refresh CodePipeline and CodeBuild. Observe test/build image ECR publication and the CodeDeploy deployment. Compare the header before and after the production traffic switch.
3. **v3 controlled failure:** Change `"fail_health": false` to `"fail_health": true` in `demo-settings.json` and commit. CodeBuild still runs tests and builds the application, but the deployed green task responds with HTTP **503** to `/healthz`. The ALB marks it unhealthy and CodeDeploy should fail rather than advance traffic. **Allow for CodeDeploy health/timeout evaluation; rollback is not instantaneous.** The production target group should continue serving the previous healthy application. Verify in the CodeDeploy execution view.
4. **v4 recovery:** Set `"fail_health": false`, commit and push. Observe a healthy deployment and a new production release.
5. **Explain**: Source → automated tests → container image → ECR → AppSpec → CodeDeploy ECS blue/green → traffic switch → failure protection. Distinguish this strategy from in-place, rolling, and immutable deployment (not executed by this demo).

For easier classroom rollback presentation, take screenshots of successful/failed execution status as a backup. You can change `APP_VERSION` via Git commit; it is shown in the hero and footer. For v1 the initial stack uses `v1-initial` in the task definition.

## Cleanup — avoid ongoing charges

The ALB and Fargate tasks cost money while provisioned. **Stop after class:**

1. In CloudFormation, delete `demo3-forma-platform` first. Wait for deletion, and check CodeDeploy deployments have ended. If `DELETE_FAILED`, inspect resource errors, stop deployments and retry. CloudFormation may fail to empty/delete the artifact bucket if it contains pipeline artifacts.
2. If the platform stack can't delete its S3 artifact bucket, empty the artifact bucket identified by the platform stack Outputs, then retry stack deletion. Delete only the Demo 3 artifact bucket, not buckets from your older demo.
3. Empty the `demo3-forma-found` ECR repository (delete images or use `aws ecr batch-delete-image`), then delete the `demo3-forma-ecr` stack.
4. Verify ALB, ECS service, CodeBuild, CodePipeline and public resources are gone. Remove the CodeConnections connection only if you no longer need it elsewhere.

## Limitations and note about real-world use

- This package is **repository-ready**, not yet deployed and not yet pushed to your GitHub account. It requires AWS credentials and your GitHub connection to perform those actions.
- Prices/products are fictional. Cart data remains inside the current browser. Checkout and newsletter deliberately do not submit data to a server.
- The intentional `fail_health` switch is for training. ALB health checks and CodeDeploy deploy-time behavior should be verified in your own AWS account before class; rollback timing varies.
- The CloudFormation deployment is tailored for one stack in `us-east-1` and one instructor account; target group names and ECR repository name must be changed for duplicate parallel installations.
- AWS SDK/CLI compatibility and account policies may require IAM adjustments during deployment. The template was authored and YAML-parsed locally, but live CloudFormation deployment has not been verified against an AWS account.

## Mapping to lesson topics

- CodeDeploy and AppSpec: `appspec.template.yaml`, CodeDeploy app and deployment group.
- Containers / ECS / Fargate: `Dockerfile`, ECR, Fargate service/task definition.
- Blue/green / target groups / traffic switch: two ALB target groups and separate 80/9000 listeners.
- Deployment safety / rollback: ALB `/healthz`, automated green check and failure case.
- CI/CD / application and infrastructure automation: GitHub, CodePipeline, CodeBuild, and CloudFormation.

AWS reference: [CodePipeline `CodeDeployToECS` blue/green action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-ECSbluegreen.html).
