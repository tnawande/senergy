# Putting it on AWS

About 15 minutes. Nothing to install: it all runs in AWS CloudShell, a terminal in your browser that's already signed in.

**Cost:** the Free plan doesn't bill you. It ends after 6 months or when the credits run out, whichever is first, and the site goes down with it unless you upgrade to the Paid plan. On the Paid plan, Lambda's monthly free allowance still applies, and storing the container images should cost a few cents a month. The setup emails you if a month passes US$1, but it doesn't stop anything by itself.

## 1. Make the database

In Neon, make a new project called `senergy`, in the AWS region closest to your AWS project (US East 2, Ohio). Keep the connection string handy, and treat it like a password.

## 2. Run the setup

1. Open the AWS console and click the CloudShell icon (`>_`).
2. Check that the Region at the top right is your project's Region.
3. Paste this and press Enter:

   ```
   git clone https://github.com/tnawande/senergy && cd senergy && bash infra/setup.sh
   ```

4. It asks for an email for cost alerts, then for the Neon connection string.

It ends by printing the live address. If it stops partway, fix what it says and run `bash infra/setup.sh` again. It picks up where it stopped.

## 3. Going live on every push

If AWS allows it on your plan, the script also prints three values to add on GitHub. After that, every push to `main` that passes the tests goes live by itself.

If it says your plan doesn't allow that, update the site from CloudShell:

```
cd senergy && git pull && bash infra/setup.sh
```

## 4. Keep the old link working

To make senergysocial.netlify.app show the new site, deploy a folder to that Netlify site containing one file called `_redirects`:

```
/*  https://YOUR-ADDRESS.lambda-url.us-east-2.on.aws/:splat  200
```

Open the old link and start a plan to check it before you rely on it.

## 5. Once 20 people have rated places

```
DATABASE_URL="your Neon string" python -m ml.train --save
```

If the model passes, commit `senergy/model.json` and push. If it doesn't, it tells you why.

## Taking it down

In CloudFormation, delete the stack called `senergy`. That removes everything on AWS except the trust in GitHub, which is under IAM > Identity providers. The database is on Neon, so delete that separately.
