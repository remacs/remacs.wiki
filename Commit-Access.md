If you've had multiple non-trivial pull requests merged, you are very welcome to become a collaborator!

This enables you to accept other people's pull requests.

## Contributors who aren't collaborators

You can see a list of all PR authors that aren't collaborators with this shell command:

```
curl 'https://api.github.com/repos/Wilfred/remacs/pulls?sort=created' | jq -r '.[] | select(.author_association != "COLLABORATOR") | .user.login' | sort | uniq -c
```