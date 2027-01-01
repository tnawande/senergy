# Putting it on AWS

About 30 to 45 minutes, mostly clicking. You need the code on GitHub in a **public** repository first.

**Cost:** new AWS accounts can start on the Free plan, which doesn't bill you. It ends after 6 months or when the credits run out, and **AWS then closes the account and the site goes down**, so upgrade to the Paid plan before that. Lambda's monthly free allowance continues on the Paid plan. Storing the container images should cost a few cents a month. The setup emails you if a month passes US$1, but it doesn't stop anything by itself.

## 1. Accounts

1. Make an AWS account at aws.amazon.com and choose the Free plan.
2. Turn on two-step login for it: search "IAM" in the console and follow the MFA prompt.
3. In Neon, make a new project called `senergy`. Copy its **pooled** connection string. Treat it like a password.

## 2. First run

1. In the AWS console, switch the region (top right) to **Canada (Central)**.
2. Open **CloudShell** (the `>_` icon) and paste:

   ```
   git clone https://github.com/tnawande/senergy && bash senergy/infra/setup.sh
   ```

3. It prints two values. On GitHub, add both under **Settings > Secrets and variables > Actions > Variables**.
4. On the **Actions** tab, re-run the latest workflow and wait for green.

## 3. Second run

In CloudShell, run `bash senergy/infra/setup.sh` again. It asks for the Neon connection string, then prints the live address.

From now on, every push to `main` that passes the tests goes live by itself.

## 4. Keep the old link working

To make senergysocial.netlify.app show the new site, deploy a folder to that Netlify site containing one file called `_redirects`:

```
/*  https://YOUR-ADDRESS.lambda-url.ca-central-1.on.aws/:splat  200
```

Open the old link and start a plan to check it before you rely on it.

## 5. Once 20 people have rated places

```
DATABASE_URL="your Neon string" python -m ml.train --save
```

If the model passes, commit `senergy/model.json` and push. If it doesn't, it tells you why.

## Taking it down

In CloudFormation, delete the stack called `senergy`. That removes everything on AWS. The database is on Neon, so delete that separately.
