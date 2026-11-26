# Discord listener

The GitHub Actions workflow runs the listener for up to 350 minutes per job.
CircleCI periodically checks for a queued or running instance and dispatches a
replacement when none exists. The check runs on a schedule, so a stopped or
failed listener is restarted at the next check.

## Setup

1. In GitHub, add repository Actions secrets:
   - `DISCORD_CHANNEL_ID`: the channel ID the script should monitor.
   - `BOT_TOKENS`: one or more tokens, separated by commas or newlines.
2. Connect the repository to CircleCI and set project environment variables:
   - `GH_TOKEN`: a fine-grained GitHub token scoped to this repository, with
     **Actions: read and write** permission.
   - `GH_REPOSITORY`: `owner/repository`.
   - `GH_REF` (optional): the branch to dispatch. If omitted, CircleCI's
     `CIRCLE_BRANCH` value is used.
3. In CircleCI project settings, add a schedule trigger for the branch
   containing `.circleci/config.yml`. Set it to run at least every five
   minutes. CircleCI schedule triggers are configured in the web app, not in
   this config file.

Keep tokens out of the repository. The CircleCI check fails visibly if its
GitHub API credentials or configuration are invalid.
