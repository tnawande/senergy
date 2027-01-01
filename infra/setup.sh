#!/usr/bin/env bash
# Puts Senergy on AWS. Made for AWS CloudShell, which is already signed in and
# has everything this needs. Running it again is safe: it picks up where it stopped.
set -euo pipefail

REPO=${1:-tnawande/senergy}
REGION=${AWS_REGION:-$(aws configure get region || true)}
[[ $REGION ]] || { echo "Set AWS_REGION to your project's Region first."; exit 1; }
export AWS_REGION=$REGION AWS_DEFAULT_REGION=$REGION AWS_PAGER=""
cd "$(dirname "$0")/.."

step() { printf '\n== %s\n' "$*"; }

stack_status() {
  aws cloudformation describe-stacks --stack-name senergy \
    --query "Stacks[0].StackStatus" --output text 2>/dev/null || true
}

# One of the template's outputs, or nothing if it doesn't exist yet.
outputs="[]"
read_outputs() {
  outputs=$(aws cloudformation describe-stacks --stack-name senergy --query "Stacks[0].Outputs" --output json)
}
output() { jq -r --arg key "$1" '.[]? | select(.OutputKey == $key).OutputValue' <<<"$outputs"; }

# Settings left out here keep the value they had last time.
deploy() {
  aws cloudformation deploy --stack-name senergy --template-file infra/template.yaml \
    --capabilities CAPABILITY_NAMED_IAM --no-fail-on-empty-changeset --parameter-overrides "$@" && return
  echo "AWS refused something. The reason:"
  aws cloudformation describe-stack-events --stack-name senergy --output text \
    --query "StackEvents[?contains(ResourceStatus,'FAILED')].[LogicalResourceId,ResourceStatusReason]" | head -5
  exit 1
}

has_image() {
  aws ecr describe-images --repository-name senergy --image-ids imageTag=latest >/dev/null 2>&1
}

account=$(aws sts get-caller-identity --query Account --output text)
step "Using AWS account $account in $REGION"

# A first attempt that failed leaves an empty stack behind that has to go.
if [[ $(stack_status) == ROLLBACK_COMPLETE ]]; then
  aws cloudformation delete-stack --stack-name senergy
  aws cloudformation wait stack-delete-complete --stack-name senergy
fi

if [[ -z $(stack_status) ]]; then
  read -rp "Email for cost alerts: " email

  step "Asking AWS to trust GitHub, so a push can go live by itself"
  provider="arn:aws:iam::$account:oidc-provider/token.actions.githubusercontent.com"
  github=()
  if message=$(aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com \
      --client-id-list sts.amazonaws.com 2>&1) || [[ $message == *EntityAlreadyExists* ]]; then
    # GitHub names repositories made after July 15, 2026 by their ID numbers too.
    subject=$(curl -fsS "https://api.github.com/repos/$REPO" |
      jq -r '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"')
    github=("GitHubLogin=$provider" "GitHubSubject=$subject")
  elif [[ $message == *AccessDenied* ]]; then
    echo "Your AWS plan doesn't allow that. Everything else still works. To update the site later, run: git pull && bash infra/setup.sh"
  else
    echo "$message"; exit 1
  fi

  step "Creating the image store, roles and cost alert"
  deploy "AlertEmail=$email" "ImageReady=false" ${github[@]+"${github[@]}"}
fi

read_outputs
images=$(output EcrRepo)
# With GitHub deploys on, GitHub sends new versions, so this only builds the first one.
if ! has_image || [[ -z $(output DeployRoleArn) ]]; then
  docker info >/dev/null 2>&1 || { echo "This step needs Docker. Run the script in AWS CloudShell instead."; exit 1; }
  step "Building the app (a few minutes)"
  tag=$(git rev-parse HEAD)
  aws ecr get-login-password | docker login --username AWS --password-stdin "${images%%/*}"
  # Lambda can't read the extra build records newer Docker adds by default.
  export BUILDX_NO_DEFAULT_ATTESTATIONS=1
  docker build --platform linux/amd64 --tag "$images:latest" --tag "$images:$tag" .
  docker push "$images:$tag"
  docker push "$images:latest"
  if aws lambda get-function --function-name senergy >/dev/null 2>&1; then
    step "Switching the site to the new version"
    aws lambda update-function-code --function-name senergy --image-uri "$images:$tag" >/dev/null
    aws lambda wait function-updated --function-name senergy
  fi
fi

if [[ -z $(output SiteUrl) ]]; then
  step "Connecting the database"
  read -rsp "Paste your Neon connection string (it won't show): " database; echo
  [[ $database == postgresql://* ]] || { echo "That should start with postgresql:// Run the script again."; exit 1; }
  step "Starting the site"
  deploy "ImageReady=true" "DatabaseUrl=$database"
  read_outputs
fi

url=$(output SiteUrl)
step "Checking that it answers"
if curl -fsS --retry 5 --retry-all-errors --retry-delay 3 --max-time 30 "${url}api/health"; then
  printf '\n\nSenergy is live: %s\n' "$url"
else
  printf '\nThe site is up at %s but the app failed to start. What it said:\n' "$url"
  aws logs tail /aws/lambda/senergy --since 10m | tail -20
  exit 1
fi

role=$(output DeployRoleArn)
if [[ $role ]]; then
  cat <<DONE

To make every push go live by itself, open this page and add three variables:
https://github.com/$REPO/settings/variables/actions
  AWS_ROLE_ARN   $role
  ECR_REPO       $images
  AWS_REGION     $REGION
DONE
fi
