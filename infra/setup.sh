#!/usr/bin/env bash
# Sets up AWS. Run it in AWS CloudShell, twice: once before the first image is
# pushed, and once after. Running it again later is safe.
set -euo pipefail

REPO=${1:-tnawande/senergy}
export AWS_REGION=ca-central-1 AWS_DEFAULT_REGION=ca-central-1 AWS_PAGER=""
cd "$(dirname "$0")"

# GitHub names repositories made after July 15, 2026 by their ID numbers too.
info=$(curl -fsS "https://api.github.com/repos/$REPO") || { echo "Can't find a public repo called $REPO."; exit 1; }
subject=$(jq -r '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"' <<<"$info")

read -rp "Email for cost alerts: " email

ready=false
args=()
if aws ecr describe-images --repository-name senergy --image-ids imageTag=latest >/dev/null 2>&1; then
  ready=true
  read -rsp "Neon connection string (it won't show as you paste): " database; echo
  [[ $database == postgresql://* ]] || { echo "That should start with postgresql://"; exit 1; }
  args=("DatabaseUrl=$database")
fi

aws cloudformation deploy --stack-name senergy --template-file template.yaml \
  --capabilities CAPABILITY_NAMED_IAM --no-fail-on-empty-changeset \
  --parameter-overrides "GitHubSubject=$subject" "AlertEmail=$email" "ImageReady=$ready" "${args[@]}"

output() {
  aws cloudformation describe-stacks --stack-name senergy \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

echo
if [[ $ready == true ]]; then
  echo "Senergy is live: $(output SiteUrl)"
else
  echo "On GitHub, open Settings > Secrets and variables > Actions > Variables and add:"
  echo "  AWS_ROLE_ARN   $(output DeployRoleArn)"
  echo "  ECR_REPO       $(output EcrRepo)"
  echo "Then re-run the latest workflow on the Actions tab. When it's green, run this script again."
fi
