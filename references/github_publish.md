# GitHub Publish

Recommended publish flow:

1. Initialize a Git repository in the skill root.
2. Add a concise `.gitignore` only if needed.
3. Commit the skill folder as a standalone repository.
4. Create a GitHub repository with the same name.
5. Add the remote and push `main`.

If GitHub authentication is not already configured, stop before trying to automate credentials.
Use the repository as a shareable package even if push is deferred.
